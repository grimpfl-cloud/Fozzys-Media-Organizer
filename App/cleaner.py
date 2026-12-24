"""Fozzys Media Organizer • local engine."""
from rates import Rates
import bundles
import os, sys, json, sqlite3, io, hashlib, threading, uuid, ctypes, stat, time
from pathlib import Path
from collections import defaultdict
from PIL import Image, ImageOps
import pillow_heif
pillow_heif.register_heif_opener()
RAW=set('cr2 cr3 nef nrw dng arw raf rw2 orf pef srw raw'.split())
PHOTO=set('jpg jpeg jpe jfif webp avif heic heif gif png tiff tif bmp'.split())|RAW
VIDEO=set('mov mp4 m4v mpg mpeg mkv mts m2ts avi webm 3gp wmv vob mxf 3g2 3gpp asf flv f4v m2t m2v mod tod dv ts ogv qt rm rmvb mpeg4 m4p'.split())
SIDE={'aae','xmp','thm','dop','json'}
Q='.Fozzy-Quarantaene'
HOME=Path(__file__).resolve().parent.parent/'Daten'
def db():
    HOME.mkdir(exist_ok=True,mode=0o700)
    c=sqlite3.connect(HOME/'index.db',timeout=30)
    c.executescript('''CREATE TABLE IF NOT EXISTS cache(p TEXT PRIMARY KEY,n INTEGER,t INTEGER,h TEXT,m TEXT);
    CREATE TABLE IF NOT EXISTS imported(q TEXT PRIMARY KEY);
    CREATE TABLE IF NOT EXISTS settings(name TEXT PRIMARY KEY,value TEXT);
    CREATE TABLE IF NOT EXISTS journal(id TEXT PRIMARY KEY,p TEXT,q TEXT,h TEXT,state TEXT);''')
    return c

def blocked(p):
    s=p.lstat()
    return stat.S_ISLNK(s.st_mode) or bool(getattr(s,'st_file_attributes',0)&1024)
def cleanpath(p):
    if any(blocked(a) for a in [p,*p.parents] if a!=a.parent):
        raise ValueError('Verknüpfung im Pfad')
def stamp(p):
    s=p.stat()
    if not stat.S_ISREG(s.st_mode): raise ValueError('Keine normale Datei')
    return s.st_size,s.st_mtime_ns
def picture(p):
    if p.suffix.lower()[1:] in RAW:
        import rawpy
        with rawpy.imread(str(p)) as r:
            im=Image.fromarray(r.postprocess(half_size=True,use_camera_wb=True))
            return im,{'w':r.sizes.width,'h':r.sizes.height,'date':'','gps':False,'exif':False}
    with Image.open(p) as im:
        e=im.getexif()
        try: d=e.get_ifd(34665).get(36867) or e.get(306,'')
        except Exception: d=''
        m=dict(w=im.width,h=im.height,date=str(d)[:25],gps=bool(e.get(34853)),exif=bool(e))
        im.draft('RGB',(800,800))
        im.thumbnail((1000,1000))
        return ImageOps.exif_transpose(im).convert('RGB'),m
def metadata(p):
    im,m=picture(p)
    g=list(im.convert('L').resize((9,8),Image.Resampling.LANCZOS).tobytes())
    bits=sum((g[y*9+x]>g[y*9+x+1])<<(y*8+x) for y in range(8) for x in range(8))
    m.update(bits=bits,color=list(im.resize((2,2)).tobytes()))
    return m
_decoders=threading.BoundedSemaphore(2)
def thumb(p,second=-1):
    if p.suffix[1:].lower() in VIDEO:
        import shutil,subprocess
        ff=Path(__file__).resolve().parent/'FFmpeg'/'ffmpeg.exe' if os.name=='nt' else shutil.which('ffmpeg')
        if not ff or not Path(ff).is_file():raise ValueError('Vorschau fehlt. Bitte das vollständige ZIP entpacken.')
        if second not in (-1,0,1,5,15,30):raise ValueError('Ungültiger Zeitpunkt')
        with _decoders:
            for t in ((1,0) if second==-1 else (second,)):
                cmd=[str(ff),'-nostdin','-v','error','-protocol_whitelist','file','-threads','2']
                if t:cmd+=['-ss',str(t)]
                cmd+=['-i',str(p.absolute()),'-map','0:V:0','-an','-sn','-dn','-frames:v','1',
                      '-vf','scale=960:720:force_original_aspect_ratio=decrease:force_divisible_by=2',
                      '-threads','1','-q:v','3','-f','mjpeg','pipe:1']
                try:
                    data=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
                        creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0),timeout=20).stdout
                except subprocess.TimeoutExpired:raise ValueError('Video lädt zu lange. Bitte den Anfang wählen.')
                if data.startswith(b'\xff\xd8') and data.endswith(b'\xff\xd9'):return data
        raise ValueError('Kein Bild an dieser Stelle. Bitte einen früheren Zeitpunkt wählen.' if second>0 else 'Video nicht lesbar oder Format nicht unterstützt.')
    im,_=picture(p)
    im.thumbnail((850,700))
    buf=io.BytesIO()
    im.save(buf,'JPEG',quality=87)
    return buf.getvalue()

def digest(p,stop=None,meter=None):
    h=hashlib.sha256()
    with p.open('rb') as f:
        while b:=f.read(2**20):
            if stop and stop.is_set(): raise InterruptedError()
            h.update(b)
            if meter:meter.add(read=len(b))
    return h.hexdigest()
def compare(a,b,h,meter=None):
    check=hashlib.sha256()
    with a.open('rb') as x,b.open('rb') as y:
        while True:
            data=x.read(2**20)
            if data!=y.read(2**20): raise ValueError('Inhalt nicht mehr identisch')
            if not data: break
            check.update(data)
            if meter:meter.add(read=2*len(data))
    if check.hexdigest()!=h: raise ValueError('Datei geändert')
def move_no_replace(a,b):
    if os.name=='nt': os.rename(a,b)
    else:
        lib=ctypes.CDLL(None,use_errno=True)
        if lib.renameat2(-100,os.fsencode(a),-100,os.fsencode(b),1):
            raise OSError(ctypes.get_errno(),'Sicheres Verschieben verweigert oder Ziel belegt')
def protect(p,rules=None):
    info=bundles.inspect(p,rules or bundles.settings())
    return info['lock'] or info['live']

def destination():
    with db() as c:
        row=c.execute("SELECT value FROM settings WHERE name='quarantine'").fetchone()
        return row[0] if row else ''

def save_destination(value):
    import tempfile
    value=value.strip().strip('"')
    if value:
        path=Path(value)
        if not path.is_absolute() or '..' in path.parts:
            raise ValueError('Bitte einen vollständigen lokalen Pfad oder Netzwerkpfad eingeben.')
        if not path.exists():
            cleanpath(path.parent)
            path.mkdir()
        cleanpath(path)
        if not path.is_dir():raise ValueError('Bitte einen Ordner wählen.')
        with tempfile.NamedTemporaryFile(dir=path,prefix='.schreibprobe-') as f:
            f.write(b'OK')
            f.flush()
        value=str(path)
    with db() as c:
        c.execute("INSERT OR REPLACE INTO settings VALUES('quarantine',?)",(value,))
    return value

def check_destination(target):
    if target:
        cleanpath(Path(target))
        if not Path(target).is_dir():raise ValueError('Quarantäneordner nicht erreichbar. Bitte Verbindung prüfen.')

def archived():
    with db() as c:
        return {Path(row[0]) for row in c.execute("SELECT q FROM journal WHERE state!='zurück' UNION SELECT q FROM imported")}

def quarantine_relative(source):
    if not source.is_absolute():raise ValueError('Absoluter Quellpfad erforderlich.')
    drive=source.drive.replace('\\','/')
    if drive.upper().startswith('//?/UNC/'):drive='//'+drive[8:]
    elif drive.startswith('//?/'):drive=drive[4:]
    if drive.startswith('//'):
        parts=('NAS',*drive[2:].split('/'),*source.parts[1:])
    elif drive:
        parts=(drive.rstrip(':'),*source.parts[1:])
    else:
        parts=source.parts[1:]
    if any(n in ('','.','..') or ':' in n or '/' in n or '\\' in n for n in parts):
        raise ValueError('Ungültiger Quellpfad')
    return Path(*parts)

def ensure_parent(base,to):
    cleanpath(base)
    current=base
    for part in to.parent.relative_to(base).parts:
        if part in ('..','.') or Path(part).anchor:raise ValueError('Ungültiger Unterordner')
        current=current/part
        current.mkdir(exist_ok=True)
        if blocked(current) or not current.is_dir():raise ValueError('Unsicherer Zielpfad')
    cleanpath(to.parent)

def history():
    with db() as c:
        return [dict(id=i,p=p,q=q,state=s) for i,p,q,s in c.execute("SELECT id,p,q,state FROM journal WHERE state!='zurück' ORDER BY rowid DESC")]
def quarantine_thumb(uid):
    with db() as c:
        row=c.execute("SELECT q FROM journal WHERE id=? AND state!='zurück'",(uid,)).fetchone()
    if not row:raise ValueError('Eintrag nicht mehr verfügbar')
    path=Path(row[0])
    if os.name=='nt' and len(str(path))>=248 and not str(path).startswith('\\\\?\\'):
        raw=str(path)
        path=Path('\\\\?\\UNC\\'+raw[2:] if raw.startswith('\\\\') else '\\\\?\\'+raw)
    try:
        cleanpath(path)
        stamp(path)
        if path.suffix[1:].lower() in VIDEO:return thumb(path)
        if path.suffix[1:].lower() not in PHOTO|{'fozzy'}:raise ValueError('Unbekannter Dateityp')
        try:return thumb(path)
        except (FileNotFoundError,PermissionError):raise
        except Exception:
            # Retry without metadata through a memory buffer for network files.
            with path.open('rb') as f:
                data=f.read(64*1024*1024+1)
            if len(data)<=64*1024*1024:
                try:
                    with Image.open(io.BytesIO(data)) as im:
                        im.thumbnail((850,700))
                        output=io.BytesIO()
                        im.convert('RGB').save(output,'JPEG',quality=85)
                        return output.getvalue()
                except Exception:pass
                import shutil,subprocess
                ff=Path(__file__).resolve().parent/'FFmpeg'/'ffmpeg.exe' if os.name=='nt' else shutil.which('ffmpeg')
                if ff and Path(ff).is_file():
                    try:
                        jpg=subprocess.run([str(ff),'-v','error','-protocol_whitelist','pipe','-i','pipe:0',
                            '-frames:v','1','-vf','scale=850:700:force_original_aspect_ratio=decrease',
                            '-threads','1','-f','mjpeg','pipe:1'],input=data,stdout=subprocess.PIPE,
                            stderr=subprocess.DEVNULL,timeout=15,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0)).stdout
                        if jpg.startswith(b'\xff\xd8') and jpg.endswith(b'\xff\xd9'):return jpg
                    except subprocess.TimeoutExpired:pass
            raise ValueError('Bildformat nicht lesbar oder Datei beschädigt')
    except FileNotFoundError:raise ValueError('Datei fehlt oder NAS-Pfad nicht erreichbar')
    except PermissionError:raise ValueError('Kein Lesezugriff auf die Datei')
    except OSError as exc:raise ValueError('Lesefehler · '+str(exc.strerror or exc))

def purge_plan():
    with db() as c:
        return c.execute("SELECT id,p,q,h FROM journal WHERE state='gesichert' ORDER BY rowid").fetchall()

def purge(scan,plan,prior):
    from videos import identity
    ok=failed=0
    scan.rates=Rates('Quarantäne löschen')
    try:
        for i,src,name,h in plan:
            if scan.stop.is_set():break
            scan.status['current']=name
            try:
                path=Path(name)
                if not path.is_absolute() or path==Path(src) or path.suffix[1:].lower() not in PHOTO|VIDEO:
                    raise ValueError('Unklarer Zielpfad')
                expected=identity(path)
                with db() as c:
                    c.execute('BEGIN IMMEDIATE')
                    row=c.execute("SELECT p,q,h FROM journal WHERE id=? AND state='gesichert'",(i,)).fetchone()
                    if row!=(src,name,h) or identity(path)!=expected:
                        raise ValueError('Eintrag verändert')
                    import safety
                    safety.purge_checked(path,expected,h,scan.rates,scan.stop)
                    c.execute("DELETE FROM journal WHERE id=?",(i,))
                ok+=1
                scan.rates.media(path.suffix[1:].lower() in VIDEO)
            except InterruptedError:break
            except Exception as e:
                failed+=1
                scan.issue(f'{name} · {e}')
            scan.status.update(done=ok+failed)
    finally:
        scan.rates.finish()
        scan.session=uuid.uuid4().hex
        scan.status.update(current='',phase=prior,summary=f'{ok} endgültig gelöscht · {failed} übersprungen · {len(plan)-ok-failed} ausstehend'+(' · Siehe Hinweise.' if failed else ''))

def restore(i,meter=None):
    with db() as c:
        row=c.execute("SELECT p,q,h FROM journal WHERE id=? AND state!='zurück'",(i,)).fetchone()
        if not row: raise ValueError('Eintrag fehlt')
        p,q,h=row
        p,q=Path(p),Path(q)
        cleanpath(p.parent)
        if not q.exists() and p.is_file() and not blocked(p) and digest(p,meter=meter)==h:
            pass
        else:
            cleanpath(q)
            if digest(q,meter=meter)!=h: raise ValueError('Quarantänedatei verändert')
            from videos import transfer,identity
            transfer(q,p,identity(q),meter)
        c.execute("UPDATE journal SET state='zurück' WHERE id=?",(i,))
class Scan:
    def __init__(self):
        self.rates=Rates()
        self.items=[]
        self.live_groups=[]
        self.rules=bundles.DEFAULT.copy()
        self.groups=[[],[]]
        self.stop=threading.Event()
        self.status=dict(phase='Bereit',count=0,photos=0,videos=0,pbytes=0,vbytes=0,done=0,total=0,
                         current='',errors=0,saved=0,cached=0,exact=0,similar=0)
        self.errors=[]
        self.session=uuid.uuid4().hex
    def issue(self,e):
        self.status['errors']+=1
        self.errors.append(str(e))
    def run(self,root,visual=False,fresh=False,photo_target=None,include_videos=False,video_only=False):
        self.rates=Rates("Ordner lesen")
        s=self.status
        try:
            self.rules=bundles.settings()
            self.root=Path(root).absolute()
            cleanpath(self.root)
            if not self.root.is_dir() or Q.casefold() in [x.casefold() for x in self.root.parts]:
                raise ValueError('Bitte einen erreichbaren Medienordner auswählen.')
            s.update(phase='Ordner lesen')
            excluded=archived()
            sizes=defaultdict(list)
            for parent,dirs,names in os.walk(self.root,onerror=self.issue):
                if self.stop.is_set(): raise InterruptedError()
                s['current']=parent
                good=[]
                for name in dirs:
                    try:
                        if photo_target is not None and Path(parent)/name==photo_target:continue
                        if name.casefold() not in {Q.casefold(),'#recycle','@eadir','.snapshot','#snapshot','$recycle.bin','@tmp','.trash','@sharesnap'} and not blocked(Path(parent)/name): good.append(name)
                    except OSError as e: self.issue(e)
                dirs[:]=sorted(good)
                stems=bundles.index(names)
                for name in sorted(names):
                    p=Path(parent)/name
                    ext=p.suffix[1:].lower()
                    if self.stop.is_set(): raise InterruptedError()
                    if video_only and ext not in VIDEO:continue
                    if photo_target is not None and not include_videos and ext not in PHOTO:continue
                    if ext not in PHOTO|VIDEO or name.startswith('._'): continue
                    try:
                        if p in excluded or blocked(p): continue
                        n,t=stamp(p)
                        if not n: continue
                    except Exception as e:
                        self.issue(e);continue
                    v=ext in VIDEO
                    if v:s['current']='Videospur prüfen'
                    info=bundles.inspect(p,self.rules,stems)
                    if info['qtRelated']:continue
                    i=len(self.items)
                    self.items.append(dict(id=i,p=str(p),n=n,t=t,v=v,m={},h='',gone=False,**info))
                    sizes[n].append(i)
                    s['videos' if v else 'photos']+=1
                    s['vbytes' if v else 'pbytes']+=n
                    s['count']+=1
                    self.rates.media(v)
            if photo_target is not None:
                s.update(phase='Fertig',current='')
                return
            s.update(phase='Prüfliste erstellen',current='Dateigrößen vergleichen')
            targets=[x for x in self.items if (not x['qt'] or x['mate']) and (len(sizes[x['n']])>1 or (visual and not x['v']))]
            if targets:self.rates=Rates('Dateien prüfen')
            s.update(phase='Dateien prüfen',total=len(targets))
            hashes=defaultdict(list)
            index=defaultdict(list)
            refs={}
            c=db()
            try:
                for x in targets:
                    if self.stop.is_set(): raise InterruptedError()
                    s['current']=x['p']
                    try:
                        p=Path(x['p'])
                        key=(str(p),x['n'],x['t'])
                        old=None if fresh else c.execute('SELECT h,m FROM cache WHERE p=? AND n=? AND t=?',key).fetchone()
                        h,m=(old[0],json.loads(old[1])) if old else ('',{})
                        same=len(sizes[x['n']])>1
                        if same and not h: h=digest(p,self.stop,self.rates)
                        if visual and not x['v'] and not m:
                            try: m=metadata(p)
                            except Exception as e: self.issue(f'Bildanalyse {p} · {e}')
                        if stamp(p)!=key[1:]: raise ValueError(f'Geändert · {p}')
                        if old and old==(h,json.dumps(m)): s['cached']+=1
                        else: c.execute('INSERT OR REPLACE INTO cache VALUES(?,?,?,?,?)',(*key,h,json.dumps(m)))
                        x.update(h=h,m=m)
                        self.rates.media(x['v'])
                        if h and not x.get('qt'): hashes[h].append(x)
                        if visual and m and (not h or len(hashes[h])==1):
                            self.similar(x,index,refs)
                    except InterruptedError: raise
                    except Exception as e: self.issue(f"{x['p']} · {e}")
                    s['done']+=1
                    if s['done']%40==0: c.commit()
            finally:
                c.commit();c.close()
            s.update(phase='Treffer gruppieren',current='Identische und ähnliche Dateien zusammenstellen',total=0,done=0)
            self.groups[0]=[g for g in hashes.values() if len(g)>1]
            self.groups[1]=[sorted(g,key=self.rank,reverse=True) for g in refs.values() if len(g)>1]
            for groups in self.groups: groups.sort(key=lambda g:sum(x['n'] for x in g[1:]),reverse=True)
            s.update(phase='Speicherübersicht erstellen',done=0,total=len(self.items),current='Ordner und Größen zuordnen')
            self.recount()
            s.update(phase='Fertig',current='',done=len(targets),total=len(targets))
        except InterruptedError: s.update(phase='Pausiert',current='')
        except Exception as e: self.issue(e);s.update(phase='Fehler',current=str(e))
        finally:self.rates.finish()
    def rank(self,x):
        m=x['m']
        return (m.get('w',0)*m.get('h',0),bool(m.get('date')),m.get('gps',False),m.get('exif',False),x['n'])
    def similar(self,x,index,refs):
        # Five disjoint bands. Every pair at Hamming distance <= 4 shares a band.
        m=x['m'];bits=m['bits']
        keys=[(k,(bits>>k)&8191) for k in range(0,64,13)]
        seen=set()
        for key in keys:
            for i in reversed(index[key][-256:]):
                if i in seen: continue
                seen.add(i)
                other=refs[i][0]['m']
                if (bits^other['bits']).bit_count()<=4 and sum(abs(a-b) for a,b in zip(m['color'],other['color']))<=216:
                    refs[i].append(x);return
        refs[x['id']]=[x]
        for k in keys: index[k].append(x['id'])
    def recount(self,photo_delta=0,photo_size=0,video=False):
        for k in (0,1):
            self.groups[k]=[[x for x in g if not x['gone']] for g in self.groups[k] if sum(not x['gone'] for x in g)>1]
        self.live_groups=bundles.groups(self)
        self.status['qtCount']=sum(bool(x.get('qt')) for x in self.items if not x['gone'])
        self.status['liveCopies']=sum(len(g)-1 for g in self.live_groups)
        self.status.update(exact=len(self.groups[0]),similar=len(self.groups[1]),
                           saved=sum(sum(x['n'] for x in g[1:]) for g in self.groups[0]))
        if photo_delta:
            self.inventory=None
            self.status['copies']=sum(len(g)-1 for g in self.groups[0])
            self.status['count']+=photo_delta
            self.status['videos' if video else 'photos']+=photo_delta
            self.status['vbytes' if video else 'pbytes']+=photo_delta*photo_size
        else:
            import album
            album.index(self)
    def quarantine(self,ids,target=None):
        if target is None:target=destination()
        check_destination(target)
        if self.status['phase']!='Fertig' or not ids: raise ValueError('Scan erforderlich')
        plan=self.selection(ids)
        try:
            for x,keep in plan:self.put(x,keep,target=target)
        finally:self.recount()

    def selection(self,ids):
        if self.status['phase']!='Fertig' or not ids:raise ValueError('Keine Auswahl')
        ids=set(ids)
        plan=[]
        for group in self.groups[0]:
            chosen=[x for x in group if x['id'] in ids]
            if not chosen: continue
            keep=[x for x in group if x['id'] not in ids]
            if not keep: raise ValueError('Eine Kopie muss bleiben.')
            for x in chosen: plan.append((x,keep[0]))
        if len(plan)!=len(ids): raise ValueError('Nur identische Dateien erlaubt')
        return plan

    def put(self,x,keep,prefix='',siblings=None,target='',delete=False,ignore_pairs=False):
        override=delete and ignore_pairs is True
        p,b=Path(x['p']),Path(keep['p'])
        for path,info in [(p,x),(b,keep)]:
            cleanpath(path)
            if stamp(path)!=(info['n'],info['t']): raise ValueError(f'Geändert · {path}')
        info=bundles.inspect(p,self.rules,siblings)
        if x.get('live') or info['live']:raise ValueError('HEIC und MOV nur als vollständiges Paar bereinigen')
        if ((x['lock'] or info['lock']) and not override) or os.path.samefile(p,b): raise ValueError(f'Geschützt · {p}')
        if not delete:compare(p,b,x['h'],self.rates)
        for path,info in [(p,x),(b,keep)]:
            cleanpath(path)
            if stamp(path)!=(info['n'],info['t']):raise ValueError('Während der Prüfung verändert')
        if delete:
            allowed=VIDEO if x['v'] else PHOTO
            if x['v']!=keep['v'] or p.suffix.lower()[1:] not in allowed or b.suffix.lower()[1:] not in allowed:
                raise ValueError('Nur identische Kopien desselben Medientyps dürfen gelöscht werden')
            now=bundles.inspect(p,self.rules)
            if now['live'] or (not override and now['lock']) or os.path.samefile(p,b):raise ValueError('Geschützte Datei')
            if stamp(p)!=(x['n'],x['t']) or stamp(b)!=(keep['n'],keep['t']):
                raise ValueError('Datei geändert')
            import safety
            safety.remove_copy(p,b,x['h'],self.rates,self.stop)
            x['gone']=True
            return
        return self.stash(x,prefix,target)

    def archive_path(self,x,target):
        p=Path(x['p'])
        folder=Path(target) if target else p.parent/Q
        if not target:folder.mkdir(exist_ok=True)
        cleanpath(folder)
        rel=quarantine_relative(p) if target else Path(p.name)
        if target and os.path.samefile(folder,self.root):
            folder=folder/Q
            folder.mkdir(exist_ok=True)
            cleanpath(folder)
        return folder,rel

    def destinations(self,items,target):
        source=[self.archive_path(x,target) for x in items]
        for number in range(10001):
            paths=[(folder,(folder/'Konflikte'/f'{number:03d}'/rel if number else folder/rel)) for folder,rel in source]
            for base,path in paths:ensure_parent(base,path)
            if all(not os.path.lexists(path) for _,path in paths):
                return [path for _,path in paths]
        raise FileExistsError('Kein freier Quarantänepfad. Quelle bleibt erhalten.')

    def stash(self,x,prefix,target,q=None):
        p=Path(x['p'])
        uid=prefix+uuid.uuid4().hex
        if q is None:q=self.destinations([x],target)[0]
        if os.path.lexists(q):raise FileExistsError('Quarantänepfad inzwischen belegt.')
        with db() as c:
            c.execute('INSERT INTO journal VALUES(?,?,?,?,?)',(uid,str(p),str(q),x['h'],'prüfen'))
        try:
            from videos import transfer,identity
            transfer(p,q,identity(p),self.rates)
        except Exception:
            if p.exists() and not q.exists():
                with db() as c: c.execute('DELETE FROM journal WHERE id=?',(uid,))
            raise
        x['gone']=True
        with db() as c: c.execute("UPDATE journal SET state='gesichert' WHERE id=?",(uid,))
        return uid

    def quick_photo(self,d,undo=False):
        if self.status['phase']!='Fertig' or d.get('session')!=self.session:
            raise ValueError('Bitte Ansicht aktualisieren.')
        i=d['id']
        if type(i)!=int or not 0<=i<len(self.items):raise ValueError('Bild fehlt.')
        x=self.items[i]
        p=Path(x['p'])
        if x.get('live') or x['lock'] or p.suffix.lower()[1:] not in (VIDEO if x['v'] else PHOTO):raise ValueError('Geschützter Eintrag.')
        if getattr(self,'quick_session',None)!=self.session:
            self.quick_session=self.session
            self.before_quick=list(self.groups)
            self.undos={}
        self.rates=Rates('Wiederherstellen' if undo else 'Quarantäne')
        try:
            if undo:
                if i not in self.undos or not x['gone']:raise ValueError('Kein offener Vorgang.')
                restore(self.undos[i],self.rates)
                x['n'],x['t']=stamp(p)
                x['gone']=False
                del self.undos[i]
            else:
                target=destination()
                if d.get('target')!=target:raise ValueError('Quarantäneordner wurde geändert.')
                check_destination(target)
                k=d['kind']
                if k not in (0,1) or x['gone']:raise ValueError('Aktualisiere die Ansicht.')
                group=next((g for g in self.groups[k] if any(y is x for y in g)),None)
                if not group:raise ValueError('Mindestens ein Bild muss bleiben.')
                exact=next((g for g in self.before_quick[0] if any(y is x for y in g)),None)
                if exact:
                    keep=next((y for y in exact if not y['gone'] and y is not x),None)
                    if not keep:raise ValueError('Letzte identische Kopie bleibt erhalten.')
                    uid=self.put(x,keep,target=target)
                else:
                    if k!=1 or x['v']:raise ValueError('Keine identische Kopie.')
                    keep=next(y for y in group if y is not x)
                    for item in (keep,x):
                        path=Path(item['p'])
                        cleanpath(path)
                        if stamp(path)!=(item['n'],item['t']):raise ValueError('Bild wurde verändert.')
                    h=digest(p,meter=self.rates)
                    if (x['h'] and x['h']!=h) or protect(p,self.rules) or stamp(p)!=(x['n'],x['t']):
                        raise ValueError('Foto geändert oder geschützt.')
                    x['h']=h
                    uid=self.stash(x,'',target)
                self.undos[i]=uid
            self.rates.media(x['v'])
            self.groups=list(self.before_quick)
            self.recount(1 if undo else -1,x['n'],x['v'])
            self.session=self.quick_session=uuid.uuid4().hex
            self.status['summary']=('Video' if x['v'] else 'Foto')+(' wiederhergestellt' if undo else ' in Quarantäne')
            return dict(session=self.session)
        finally:self.rates.finish()

    def bulk_plan(self,media,rule,delete=False,ignore_pairs=False):
        override=delete and ignore_pairs is True
        if self.status['phase']!='Fertig':raise ValueError('Scan erforderlich')
        if media not in ('all','photo','video') or rule not in ('old','new','path'):raise ValueError('Ungültige Auswahl')
        plan=[]
        groups=0
        protected=0
        for g in self.groups[0]:
            if delete and len({x['v'] for x in g})>1:continue
            eligible=[x for x in g if media=='all' or x['v']==(media=='video')]
            if not eligible:continue
            def protected_item(x):return x.get('live') or x.get('review') or x['lock']
            protected+=sum(bool(protected_item(x)) for x in eligible)
            if any(x.get('live') for x in g):continue
            def priority(x):
                return ((media=='all' or x['v']==(media=='video')) and (not protected_item(x)), x['t'] if rule=='old' else -x['t'] if rule=='new' else len(x['p']),x['p'].casefold())
            keep=min(g,key=priority)
            chosen=[x for x in eligible if x is not keep and not protected_item(x)]
            groups+=bool(chosen)
            plan.extend((x,keep) for x in chosen)
        return plan,groups,protected

    def batch(self,plan,prefix,undo=False,target=None,delete=False,ignore_pairs=False):
        if target is None:target=destination()
        self.rates=Rates('Wiederherstellen' if undo else 'Löschen' if delete else 'Quarantäne')
        from collections import Counter
        ok=failed=0
        directory=None
        if not undo:plan.sort(key=lambda pair:os.path.dirname(pair[0]['p']))
        try:
            for action in plan:
                if self.stop.is_set():break
                name=action['p'] if undo else action[0]['p']
                self.status['current']=name
                try:
                    if undo:restore(action['id'],self.rates)
                    else:
                        parent=Path(name).parent
                        if directory!=parent:
                            siblings=bundles.index(os.listdir(parent))
                            directory=parent
                        self.put(*action,prefix,siblings,target,delete,ignore_pairs)
                    self.rates.media(Path(name).suffix[1:].lower() in VIDEO)
                    ok+=1
                except Exception as e:
                    failed+=1
                    self.issue(f'{name} · {e}')
                self.status.update(done=ok+failed)
        finally:
            self.rates.finish()
            if not undo:self.recount()
            self.session=uuid.uuid4().hex
            verb='wiederhergestellt' if undo else ('direkt gelöscht' if delete else 'in Quarantäne')
            self.status.update(current='',phase='Bereit' if undo else 'Fertig',
                summary=f'{ok} {verb} · {failed} Fehler · {len(plan)-ok-failed} ausstehend'+(' · Bitte neu scannen.' if undo else ''))
