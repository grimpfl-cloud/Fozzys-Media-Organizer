import safety
import bundles,quicktime
"""Plan before moving. Never replace an existing destination."""
import csv, io, re, threading, uuid, datetime, errno, os, shutil
from rates import Rates,CountWrites
from pathlib import Path
from collections import Counter
from pymediainfo import MediaInfo
from cleaner import ensure_parent, archived, Scan, VIDEO, cleanpath, blocked, stamp, VIDEO, PHOTO, SIDE, Q, move_no_replace, HOME, digest

EXT=VIDEO|set('3g2 3gpp asf flv f4v m2t m2v mod tod dv ts ogv qt rm rmvb mpeg4 m4p'.split())
SKIP={Q.casefold(),'#recycle','@eadir','.snapshot','#snapshot','$recycle.bin','@tmp','.trash','@sharesnap'}
UNKNOWN='Ohne Aufnahmejahr'
import dates
def open_media(p):
    if os.name=='nt':os.startfile(str(p),'open')
    else:
        import subprocess,sys
        subprocess.run([sys.executable,str(Path(__file__).with_name('linux.py')),'open',str(p)],check=True)

from cleaner import compare,protect
def year_for(path,allow_encoded=True):
    return dates.video(path,allow_encoded,MediaInfo)
photo_year=dates.photo
filename_year=dates.named

def target_hashes(job,b,sizes):
    out={}
    if not b.exists():return out
    excluded=archived()
    def fail(e):raise e
    for parent,dirs,names in os.walk(b,onerror=fail):
        job.s['current']=parent
        if job.stop.is_set():break
        dirs[:]=[d for d in dirs if d.casefold() not in SKIP and not blocked(Path(parent)/d)]
        companions=bundles.index(names)
        for name in names:
            if job.stop.is_set():break
            p=Path(parent)/name
            if p in excluded or p.suffix[1:].lower() not in PHOTO|VIDEO or blocked(p):continue
            job.s['checked']+=1
            n=stamp(p)[0]
            if n in sizes:
                if bundles.inspect(p,job.scan.rules,companions)['qtRelated']:continue
                job.s['current']='Zielabgleich · '+str(p)
                sig=identity(p)
                h=digest(p,job.stop,job.rates)
                validate(p,sig)
                out.setdefault((n,h,p.suffix[1:].lower() in VIDEO),(str(p),sig))
    return out

def identity(p):
    cleanpath(p)
    s=p.stat()
    return (*stamp(p),s.st_dev,s.st_ino)
def validate(p,expected):
    if identity(p)!=expected: raise ValueError('Quelle verändert. Bitte neu planen.')
def transfer(p,to,expected,meter=None):
    validate(p,expected)
    cleanpath(to.parent)
    if os.path.lexists(to):raise FileExistsError('Ziel inzwischen belegt')
    try:
        move_no_replace(p,to)
        if meter:meter.add(renamed=1)
        return
    except OSError as e:
        if e.errno not in (errno.EXDEV,errno.ENOTSUP,errno.ENOSYS,errno.EINVAL) and getattr(e,'winerror',0)!=17:raise
    # Another volume: publish a verified copy, then remove the unchanged source.
    if os.name=='nt':
        import winmeta
        original=winmeta.times(p)
    tmp=to.parent/('.fozzy-'+uuid.uuid4().hex+'.part')
    made=False
    try:
        with p.open('rb') as src,tmp.open('xb') as dst:
            made=True
            shutil.copyfileobj(src,CountWrites(dst,meter) if meter else dst,4*1024*1024)
            dst.flush()
            os.fsync(dst.fileno())
        if os.name!='nt':shutil.copystat(p,tmp)
        validate(p,expected)
        checksum=digest(p,meter=meter)
        if digest(tmp,meter=meter)!=checksum:raise IOError('Kopie stimmt nicht überein')
        if os.name=='nt':
            winmeta.apply(tmp,original)
            shutil.copymode(p,tmp)
        move_no_replace(tmp,to)
        made=False
        validate(p,expected)
        if stamp(to)[0]!=expected[0]:raise IOError('Bitte beide Dateien prüfen')
        safety.remove_copy(p,to,checksum,meter,check_pairs=False)
    finally:
        if made:tmp.unlink(missing_ok=True)
def separate(a,b):
    if not a.is_absolute() or not b.is_absolute():raise ValueError('Bitte für Quellordner und Zielordner vollständige Pfade angeben.')
    a,b=Path(os.path.abspath(a)),Path(os.path.abspath(b))
    cleanpath(a)
    if not a.is_dir():raise ValueError('Quellordner fehlt')
    if not b.exists():cleanpath(b.parent)
    else:cleanpath(b)
    if b.exists() and not b.is_dir():raise ValueError('Das Ziel ist kein Ordner.')
    if a==b or (b.exists() and a.samefile(b)) or b in a.parents:
        raise ValueError('Wähle als Zielordner einen anderen Ordner außerhalb oder unterhalb des Quellordners.')
    if any(v.casefold() in SKIP for v in a.parts+b.parts):raise ValueError('Systemordner ausgeschlossen')
    return a,b
class Job:
    def __init__(self):
        self.rates=Rates()
        self.rows=[]
        self.stop=threading.Event()
        self.s=dict(id=uuid.uuid4().hex,state='Bereit',src='',dst='',current='',total=0,done=0,
                    moved=0,deleted=0,checked=0,deleteCount=0,skipped=0,errors=0,years={},message='',size=0)
    def running(self):
        return self.s['state'] in ('Suche','Vorschau läuft','Verschieben')
    def start(self,fn,*args):
        def work():
            try:fn(*args)
            except InterruptedError:self.rates.finish();self.s.update(state='Abgebrochen',current='')
            except Exception as e:self.rates.finish();self.s.update(state='Fehler',message=str(e),current='')
        threading.Thread(target=work,daemon=False).start()
    def plan(self,src,dst,pairs,encoded,kind='video',unique=False,scan=None,allphotos=False,byyear=True,policy='normal',filedate=False):
        if kind not in ('photo','video','both'):raise ValueError('Ungültige Medienart')
        if policy not in ('normal','merge','prune'):raise ValueError('Unbekannte Aktion')
        cleanup=policy!='normal'
        if cleanup:unique=True
        self.s.update(policy=policy,filedate=filedate,stage='Quelle durchsuchen')
        a,b=separate(Path(src),Path(dst))
        self.a,self.b,self.pairs=a,b,pairs
        self.s.update(src=str(a),dst=str(b),state='Suche',kind=kind,unique=unique)
        self.allphotos=allphotos
        if allphotos and not cleanup and (unique or not pairs):raise ValueError('Ungültiger Medienmodus')
        self.s.update(allphotos=allphotos,byyear=byyear)
        self.video_only=kind=='video'
        if allphotos or kind in ('video','both') or scan is None or scan.status['phase']!='Fertig' or scan.root!=a:
            scan=Scan()
            scan.stop=self.stop
            self.walk=scan
            scan.run(a,photo_target=b if allphotos or self.video_only else None,include_videos=kind in ('video','both'),video_only=self.video_only)
            if self.stop.is_set():
                self.s.update(state='Abgebrochen')
                return
            if scan.status['phase']!='Fertig':raise ValueError(scan.status['current'])
        self.scan=scan
        self.s['errors']=scan.status['errors']
        self.s['qtCount']=sum(bool(x.get('qt')) for x in scan.items if not x['gone'])
        self.s.update(state='Vorschau läuft',stage='Quellliste aufbauen',current=str(a))
        found=[x for x in scan.items if not x['gone'] and not x.get('qt') and (kind=='both' or x['v']==(kind=='video'))
               and not Path(x['p']).is_relative_to(b)]
        self.rates=Rates('Zielabgleich' if unique else 'Vorschau')
        self.s.update(state='Vorschau läuft',total=len(found),found=len(found),
                      paired=sum(x['lock'] for x in found))
        for issue in scan.errors:
            self.rows.append(dict(src=issue,dst='',reason='',n=0,status='Lesefehler'))
        self.s.update(stage='Ziel durchsuchen und vergleichen' if unique else 'Aufnahmejahre ermitteln',current=str(b))
        existing=target_hashes(self,b,{x['n'] for x in found}) if unique else {}
        self.rates=Rates('Vorschau')
        sizes=Counter(x['n'] for x in found)
        self.s.update(stage='Jahre und Aktionen ermitteln',current='')
        target_sizes={k[0] for k in existing}
        planned={}
        taken={}
        years=Counter()
        for x in found:
            p,paired=Path(x['p']),x['lock']
            if self.stop.is_set():break
            self.s.update(current=str(p))
            row=dict(src=str(p),dst='',reason='',status='Geplant',n=0)
            try:
                sig=identity(p)
                if not sig[0]:raise ValueError('Leere Datei')
                row.update(sig=sig,n=sig[0])
                if sig[:2]!=(x['n'],x['t']):raise ValueError('Seit dem Scan geändert')
                key=None
                if unique and (sizes[x['n']]>1 or x['n'] in target_sizes):
                    key=(x['n'],x['h'] or digest(p,self.stop,self.rates),x['v'])
                year,reason=dates.filesystem(p) if filedate else (year_for(p,encoded) if x['v'] else photo_year(p))
                row['reason']=reason+(' · '+x['reason'] if x.get('reason') else '')
                if x.get('qtRelated') or (cleanup and (x.get('live') or x.get('review'))) or (paired and (allphotos or not pairs or cleanup)):
                    row['status']='Geschützt'
                    self.s['skipped']+=1
                else:
                    hit=existing.get(key) or planned.get(key)
                    if hit and cleanup:
                        to,target_sig=hit
                        row.update(dst=to,year=year,delete=True,expected=target_sig,hash=key[1],
                            status='Löschen · im Zielordner vorhanden' if target_sig else 'Löschen · nach Verschieben')
                        row['plannedStatus']=row['status']
                        self.s['deleteCount']+=1
                    elif hit or policy=='prune':
                        row['status']=('Schon im Ziel' if key in existing else 'Zusätzliche Kopie') if hit else 'Fehlt im Zielordner · bleibt im Quellordner'
                        self.s['skipped']+=1
                    else:
                        relative=p.relative_to(a)
                        base=b/year if byyear else b
                        dest=base/relative
                        if policy=='merge':
                            num=0
                            while os.path.lexists(dest) or dest in taken:
                                num+=1
                                if num>10000:raise ValueError('Kein freier Zielpfad')
                                dest=base/'Konflikte'/f'{num:03d}'/relative
                            if num:row['reason']+=' · Ausweichordner'
                        if os.path.lexists(dest) or dest in taken:
                            row['status']='Ziel belegt · bleibt im Quellordner'
                            row['reason']+=' · '+str(dest)
                            self.s['skipped']+=1
                            self.s['conflicts']=self.s.get('conflicts',0)+1
                        else:
                            taken[dest]=True
                            row.update(dst=str(dest),year=year,status='Verschieben' if cleanup else 'Geplant')
                            row['plannedStatus']=row['status']
                            if key:planned[key]=(str(dest),None)
                    if row['dst']:
                        years[year]+=1
                        self.s['size']+=sig[0]
                if hit_info:=existing.get(key):
                    row.update(match=hit_info[0],fingerprint=hit_info[1],proof=key[1])
                elif row['status']=='Ziel belegt · bleibt im Quellordner' and dest.is_file() and not blocked(dest):
                    ds=identity(dest)
                    row.update(match=str(dest),fingerprint=ds)
                    if ds[0]==sig[0] and not bundles.inspect(dest,self.scan.rules)['qtRelated']:
                        h=digest(p,self.stop,self.rates)
                        if digest(dest,self.stop,self.rates)==h:
                            row.update(proof=h,status='Schon im Ziel')
                if row.get('proof') and not (paired or x.get('review') or x.get('live')):
                    row['canRemove']=True
                self.rates.media(x['v'])
            except InterruptedError:raise
            except Exception as e:
                self.s['errors']+=1
                row['status']=str(e)
            self.rows.append(row)
            self.s['done']+=1
        self.rates.finish()
        self.s.update(selected=sum(years.values()),selectedSize=self.s['size'],revision=0,
                      suffixes=sorted({Path(r['src']).suffix.lower() for r in self.rows if r['dst']}))
        self.s.update(state='Abgebrochen' if self.stop.is_set() else 'Vorschau',current='',years=dict(sorted(years.items())))
    def preview_action(self,index,action,revision):
        if self.s['state']!='Vorschau' or revision!=self.s['revision'] or not 0<=index<len(self.rows):
            raise ValueError('Vorschau veraltet. Bitte neu planen.')
        r=self.rows[index]
        def checked(key,sig,root):
            if not r.get(key) or not r.get(sig):raise ValueError('Datei ist nicht verfügbar.')
            f=Path(r[key])
            if not f.is_relative_to(root) or f.suffix[1:].lower() not in PHOTO|VIDEO:
                raise ValueError('Ungültiger Medienpfad')
            validate(f,r[sig])
            return f
        if action=='target':
            open_media(checked('match','fingerprint',self.b))
            return True
        if r.get('removed'):raise ValueError('Quelle bereits gelöscht.')
        p=checked('src','sig',self.a)
        if action=='source':
            open_media(p)
            return True
        if action!='remove' or not r.get('canRemove'):raise ValueError('Keine bestätigte Kopie.')
        separate(self.a,self.b)
        to=checked('match','fingerprint',self.b)
        def guard():
            validate(p,r['sig'])
            validate(to,r['fingerprint'])
            if p.is_relative_to(self.b) or os.path.samefile(p,to) or p.stat().st_nlink>1:
                raise ValueError('Quelle und Ziel sind nicht unabhängig.')
            info=bundles.inspect(p,self.scan.rules)
            if info['lock'] or info['review'] or info['live'] or bundles.inspect(to,self.scan.rules)['qtRelated']:
                raise ValueError('Dateiverbund oder unklarer Inhalt. Quelle bleibt erhalten.')
        guard()
        validate(p,r['sig'])
        validate(to,r['fingerprint'])
        safety.remove_copy(p,to,r['proof'])
        if r['dst']:
            if r.get('selected',True):
                self.s['selected']-=1
                self.s['selectedSize']-=r['n']
                if r.get('delete'):self.s['deleteCount']-=1
            self.s['size']-=r['n']
            self.s['years'][r['year']]-=1
            if not self.s['years'][r['year']]:del self.s['years'][r['year']]
        else:self.s['skipped']-=1
        r.update(removed=True,canRemove=False,selected=False,dst='',status='Quelle gelöscht')
        self.s['deleted']+=1
        self.s['revision']+=1
        for item in self.scan.items:
            if item['p']==str(p):item['gone']=True
        if not self.allphotos and not self.video_only:self.scan.recount()
        return True

    def select(self,mode,flag,value=None):
        if self.s['state']!='Vorschau':raise ValueError('Neue Vorschau erforderlich.')
        if mode=='row':
            i=int(value)
            if not 0<=i<len(self.rows) or not self.rows[i]['dst']:raise ValueError('Datei ist gesperrt')
            indices=[i]
        elif mode=='page':
            i=max(0,int(value))*60
            indices=range(i,min(i+60,len(self.rows)))
        elif mode in ('all','year','suffix'):
            indices=range(len(self.rows))
        else:raise ValueError('Auswahl unbekannt')
        for i in indices:
            r=self.rows[i]
            if not r['dst']:continue
            if mode=='year' and r['year']!=value:continue
            if mode=='suffix' and Path(r['src']).suffix.lower()!=value:continue
            if r.get('selected',True)!=flag:
                self.s['selected']+=1 if flag else -1
                self.s['selectedSize']+=r['n'] if flag else -r['n']
                if r.get('delete'):self.s['deleteCount']+=1 if flag else -1
            r.update(selected=flag,status=r.get('plannedStatus','Geplant') if flag else 'Abgewählt')
        self.s['revision']+=1

    def begin(self,revision):
        if self.s['state']!='Vorschau' or not self.s['selected'] or revision!=self.s['revision']:
            raise ValueError('Auswahl hat sich geändert. Bitte Vorschau neu laden.')
        self.rates=Rates('Verschieben')
        self.s.update(state='Verschieben',stage='Aktionen starten',done=0,total=self.s['selected'],
                      skipped=self.s['skipped']+sum(self.s['years'].values())-self.s['selected'])

    def move(self):
        self.rates=Rates("Verschieben")
        separate(self.a,self.b)
        self.b.mkdir(exist_ok=True)
        cleanpath(self.b)
        HOME.mkdir(exist_ok=True,mode=0o700)
        log=HOME/('Mediensortierung-'+self.s['id']+'.csv')
        self.s['message']='Protokoll auf dem PC · '+str(log)
        with log.open('x',encoding='utf-8-sig',newline='') as f:
            writer=csv.writer(f,delimiter=';')
            writer.writerow(['Quelle','Ziel','Status'])
            published={}
            current_folder=None
            for row in self.rows:
                if self.stop.is_set():break
                if not row['dst'] or not row.get('selected',True):continue
                p,to=Path(row['src']),Path(row['dst'])
                self.s.update(current=str(p),stage='Kopie prüfen und löschen' if row.get('delete') else 'Verschieben')
                writer.writerow([str(p),str(to),'Beginn'])
                f.flush()
                try:
                    if current_folder!=p.parent or p.suffix[1:].lower() in VIDEO|quicktime.STILLS:
                        companions=bundles.index(os.listdir(p.parent))
                        current_folder=p.parent
                    info=bundles.inspect(p,self.scan.rules,companions)
                    if info['qtRelated'] or ((self.allphotos or not self.pairs) and info['lock']) or (self.s.get('policy')!='normal' and (info['live'] or info['review'])):
                        raise ValueError('Dateiverbund · '+info['reason'])
                    cleanpath(self.b)
                    if row.get('delete'):
                        expected=row.get('expected') or published.get(str(to))
                        if not expected or not to.is_relative_to(self.b):
                            raise ValueError('Zielkopie wurde nicht verschoben. Quelle bleibt erhalten.')
                        validate(p,row['sig']);validate(to,expected)
                        if bundles.inspect(to,self.scan.rules)['qtRelated']:raise ValueError('Keine eigenständige Zielkopie')
                        if os.path.samefile(p,to) or protect(p,self.scan.rules):raise ValueError('Geschützt · bleibt im Quellordner')
                        validate(p,row['sig']);validate(to,expected)
                        if self.stop.is_set():break
                        safety.remove_copy(p,to,row['hash'],self.rates,self.stop)
                        row['status']='Gelöscht'
                        self.s['deleted']+=1
                    else:
                        ensure_parent(self.b,to)
                        transfer(p,to,row['sig'],self.rates)
                        if self.s.get('policy')=='merge':published[str(to)]=identity(to)
                        row['status']='Verschoben'
                        self.s['moved']+=1
                    self.rates.media(p.suffix[1:].lower() in EXT)
                except Exception as e:
                    row['status']='Fehler · '+str(e)
                    self.s['errors']+=1
                writer.writerow([str(p),str(to),row['status']])
                f.flush()
                self.s['done']+=1
        self.rates.finish()
        self.s.update(stage='Bestand aktualisieren',current='')
        moved={r['src'] for r in self.rows if r['status'] in ('Verschoben','Gelöscht')}
        for x in self.scan.items:
            if x['p'] in moved:x['gone']=True
        if not self.allphotos and not self.video_only:self.scan.recount()
        self.s.update(state='Angehalten' if self.stop.is_set() else 'Fertig',current='')
    def export(self):
        out=io.StringIO()
        w=csv.writer(out,delimiter=';')
        w.writerow(['Quelle','Ziel','Grundlage','Bytes','Status'])
        for r in self.rows:
            w.writerow([r['src'],r.get('match') or r['dst'],r['reason'],r['n'],r['status']])
        return out.getvalue().encode('utf-8-sig')
