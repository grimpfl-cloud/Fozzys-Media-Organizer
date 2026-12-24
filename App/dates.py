"""Datumsquellen für Fotos und Videos."""
import datetime as dt,re

def valid(y):
    return 1800<=int(y)<=dt.date.today().year

def dated(value,label,reverse=False):
    for m in re.finditer(r'(?<!\d)((?:18|19|20)\d\d)[-:_. /]?(\d\d)[-:_. /]?(\d\d)(?!\d)|(?<!\d)(\d{1,2})[-. /](\d{1,2})[-. /]((?:18|19|20)\d\d)(?!\d)',str(value)):
        parts=m.groups()
        y,mo,d=parts[:3] if parts[0] else parts[3:][::-1]
        try:
            date=dt.date(int(y),int(mo),int(d))
            if valid(y) and date not in (dt.date(1904,1,1),dt.date(1970,1,1)):
                return y,label+' · '+date.strftime('%d.%m.%Y')
        except ValueError:pass

def named(p):
    stem=re.sub(r'(?<!\d)(\d{8})\d{6}(?:\d{3})?(?!\d)',r'\1',p.stem)
    return dated(stem,'Dateiname')

def filesystem(p):
    try:
        st=p.stat()
        times=[]
        for field,label in [('st_mtime','Datei geändert'),('st_birthtime','Datei erstellt')]:
            t=getattr(st,field,None)
            if t is None or t<=0:continue
            d=dt.datetime.fromtimestamp(t)
            if valid(d.year) and d.year>=1971:times.append((d,label))
        if times:
            d,label=min(times)
            return str(d.year),label+' · '+d.strftime('%d.%m.%Y')
    except (OSError,ValueError,OverflowError):pass
    return 'Ohne Aufnahmejahr','Kein plausibles Datum'

def photo(p):
    from PIL import Image
    secondary=None
    try:
        with Image.open(p) as im:
            exif=im.getexif()
            try:tags=exif.get_ifd(34665)
            except Exception:tags={}
            for key,source in [(36867,'EXIF-Aufnahme'),(36868,'Digitalisierung')]:
                result=dated(tags.get(key) or exif.get(key),source)
                if result:return result
            try:
                gps=exif.get_ifd(34853)
                result=dated(gps.get(29),'GPS-Datum')
                if result:return result
            except Exception:pass
            xmp=im.info.get('xmp') or im.info.get('XML:com.adobe.xmp','')
            for tag in ('DateTimeOriginal','DateCreated','CreateDate'):
                m=re.search(tag+r'[^0-9]{1,6}([0-9:T._ -]+)',str(xmp))
                if m:
                    result=dated(m[1],'XMP')
                    if result:return result
            secondary=dated(exif.get(306),'EXIF-Dateidatum')
    except Exception:pass
    return named(p) or secondary or filesystem(p)

def video(p,encoded,info):
    try:
        media=info.parse(str(p),parse_speed=0.25)
        tracks=media.general_tracks+media.video_tracks
    except Exception:tracks=[]
    for field,label in [('recorded_date','Aufnahme'),('original_date','Originaldatum'),('creation_time','Erstellung im Video'),('comapplequicktimecreationdate','QuickTime')]:
        for track in tracks:
            result=dated(getattr(track,field,None),label)
            if result:return result
    result=named(p)
    if result:return result
    if encoded:
        for track in tracks:
            result=dated(getattr(track,'encoded_date',None),'Kodierdatum')
            if result:return result
    return filesystem(p)
