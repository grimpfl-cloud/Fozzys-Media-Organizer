import bundles
from cleaner import Scan, history, restore, thumb, Path, os, json, threading, io
import csv, secrets
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import album, cleaner, icloud
cloud = icloud.Assistant()
from cleaner import destination,save_destination,check_destination
from videos import Job
job=Job()
scan=Scan()
lock=threading.Lock()
token=secrets.token_urlsafe(30)
closing=False
pick=None
shutdown=None
install_update=None
close_for_update=None
ready_check=None
def report():
    out=io.StringIO()
    w=csv.writer(out,delimiter=';')
    w.writerow(['Treffer','Gruppe','Pfad','Bytes','Pixelbreite','Pixelhöhe','Aufnahmedatum','GPS vorhanden','Schutz'])
    def safe(v):return "'"+v if str(v).lstrip().startswith(('=','+','-','@')) else v
    for kind,groups in zip(['Identisch','Ähnlich'],scan.groups):
        for i,g in enumerate(groups,1):
            for x in g:
                m=x['m']
                w.writerow([kind,i,safe(x['p']),x['n'],m.get('w',''),m.get('h',''),safe(m.get('date','')),m.get('gps',''),x.get('reason','')])
    return out.getvalue().encode('utf-8-sig')
def api(a,d):
    global scan,job,closing,ready_check
    if a=='updateReady':
        with lock:
            if ready_check:
                ready_check()
                ready_check=None
        return True
    if closing:raise ValueError('Fenster wird geschlossen.')
    if a=='language':
        if d.get('value') not in ('de','en'):raise ValueError('Language')
        with cleaner.db() as c:c.execute("INSERT OR REPLACE INTO settings VALUES('language',?)",(d['value'],))
        return True
    if a in ('updateSettings','updateSave','updateCheck'):
        import updates
        if a=='updateSettings':return dict(updates.settings(),installable=callable(install_update))
        if a=='updateSave':return updates.save(d)
        return updates.check(bool(d.get('automatic')),d.get('download'))
    if a=='cloudCSV':return cloud.report(d.get('id'))
    if a=='cloudStatus':return cloud.status(d)
    if a=='cloudStop':
        cloud.stop.set()
        return True
    if a=='videoStatus':
        current=job
        state=dict(current.s,rates=current.rates.snapshot())
        if state['state']=='Suche' and hasattr(current,'walk'):
            st=current.walk.status
            state.update(rates=current.walk.rates.snapshot(),current=st['current'],seen=st['count'],stage=st['phase'],done=st['done'],total=st['total'])
        return state
    if a=='videoStop':
        job.stop.set()
        return True
    if a=='qGet':return destination()
    if a=='pick':
        with lock:
            if closing:raise ValueError('Fenster wird geschlossen.')
            return pick()
    if a=='status':
        current=scan
        return dict(current.status,session=current.session,rates=current.rates.snapshot())
    if a=='stop': scan.stop.set(); return True
    if a=='history': return history()
    if a=='issues': return scan.errors
    with lock:
        if ready_check:raise ValueError('Neustart noch nicht abgeschlossen.')
        if closing: raise ValueError("Fenster wird geschlossen.")
        if job.running(): raise ValueError('Medienauftrag läuft noch.')
        if scan.status['phase'] not in ['Fertig','Bereit','Pausiert','Fehler']: raise ValueError('Scan läuft noch.')
        if cloud.state['busy']:raise ValueError('iCloud-Auftrag läuft / iCloud job running')
        if a in ('cloudScan','cloudExport','cloudConfirm'):return cloud.action(a,d)
        if a=='updateInstall' and callable(install_update):
            if d.get('automatic') or d.get('confirmed') is not True:raise ValueError('Manueller Start erforderlich')
            work=install_update(d.get('tag'))
            closing=True
            return dict(restarting=True,backup=str(work))
        if a=='quit' and os.name=='posix' and callable(shutdown):
            closing=True
            shutdown()
            return True
        if a=='rules':return bundles.settings()
        if a=='setRules':
            saved=bundles.settings(d['rules'])
            scan=Scan();job=Job()
            return saved
        if a in ('purgePreview','purgeRun'):
            if d.get('session')!=scan.session:raise ValueError('Ansicht aktualisieren')
            plan=cleaner.purge_plan()
            if not plan:raise ValueError('Keine gesicherten Dateien vorhanden.')
            if a=='purgePreview':
                token=secrets.token_urlsafe(24)
                scan.purge_request=(token,plan)
                return dict(key=token,count=len(plan))
            if d.get('confirmed') is not True or not d.get('key') or getattr(scan,'purge_request',None)!=(d['key'],plan):
                raise ValueError('Quarantäne hat sich geändert. Bitte erneut prüfen.')
            scan.purge_request=None
            scan.stop.clear()
            prior=scan.status['phase']
            scan.status.update(phase='Quarantäne löschen',done=0,total=len(plan),cached=0,summary='')
            threading.Thread(target=cleaner.purge,args=(scan,plan,prior),daemon=False).start()
            return True
        if a in ('quickTrash','quickUndo'):
            result=scan.quick_photo(d,a=='quickUndo')
            job=Job()
            return result
        if a=='qSet':return save_destination(d['value'])
        deleting=a=='deleteSelection' or (a in ('batchPreview','batchCSV','batchRun') and d.get('action') in ('deletePhotos','deleteMedia'))
        override=deleting and d.get('ignorePairs') is True
        if override and a in ('batchRun','deleteSelection') and d.get('pairWarningAccepted') is not True:
            raise ValueError('Hinweis zum Dateiverbund bestätigen')
        if deleting and d.get('action')=='deletePhotos' and d.get('media')!='photo':raise ValueError('Nur Bilder erlaubt')
        if deleting and a in ('batchRun','deleteSelection') and d.get('confirmed') is not True:
            raise ValueError('Löschbestätigung fehlt')
        target=None
        if a in ('batchRun','move') and not deleting:
            target=destination()
            if d.get('target')!=target:raise ValueError('Quarantäneordner wurde geändert. Bitte Seite neu laden.')
            check_destination(target)
        if a in ('batchPreview','batchRun','batchCSV','batchUndo','deleteSelection','move','restore'):
            if d.get('session')!=scan.session:raise ValueError('Ansicht aktualisieren')
            undo=a in ('batchUndo','restore')
            if a=='restore':
                plan=[x for x in history() if x['id']==d['id']]
                if not plan:raise ValueError('Eintrag fehlt')
                prefix=''
                scan=Scan()
            elif a=='move':
                plan=scan.selection(d['ids'])
                prefix=''
            elif a=='deleteSelection':
                plan=scan.selection(d['ids'])
                if any(x.get('live') or x['v']!=k['v'] or (x['lock'] and not override) for x,k in plan):raise ValueError('Geschützte Auswahl')
                prefix=''
            elif undo:
                prefix=d['prefix']
                if len(prefix)!=33 or not prefix.endswith('-'):raise ValueError('Ungültige Sammelaktion')
                plan=[x for x in history() if x['id'].startswith(prefix)]
                if not plan:raise ValueError('Bereits zurückgeholt')
                scan=Scan()
            else:
                plan,groups,protected=scan.bulk_plan(d['media'],d['rule'],deleting,override)
                if a=='batchPreview':
                    return dict(count=len(plan),groups=groups,protected=protected,paired=sum(x['lock'] for x,k in plan),n=sum(x['n'] for x,k in plan),
                                examples=[[x['p'],k['p']] for x,k in plan[:4]])
                if a=='batchCSV':
                    out=io.StringIO()
                    w=csv.writer(out,delimiter=';')
                    w.writerow(['Direkt löschen' if deleting else 'In Quarantäne','Bleibt erhalten','Bytes','Möglicher Dateiverbund'])
                    for x,k in plan:w.writerow([x['p'],k['p'],x['n'],'Ja' if x['lock'] else 'Nein'])
                    return out.getvalue().encode('utf-8-sig')
                if not plan or d.get('count')!=len(plan):raise ValueError('Bitte Vorschau aktualisieren')
                prefix=secrets.token_hex(16)+'-'
            if deleting and (d.get('count')!=len(plan) or d.get('bytes')!=sum(x['n'] for x,k in plan)):
                raise ValueError('Auswahl aktualisieren')
            job=Job()
            scan.stop.clear()
            scan.status.update(phase='Wiederherstellung' if undo else 'Sammelaktion',done=0,total=len(plan),cached=0,summary='')
            threading.Thread(target=scan.batch,args=(plan,prefix,undo,target,deleting,override),daemon=False).start()
            return True
        if a=='videoPlan':
            job=Job()
            job.s.update(state='Suche',src=d['src'],dst=d['dst'],pairs=d['pairs'],encoded=d['encoded'])
            allphotos=bool(d.get('allphotos'))
            job.s.update(kind=d['kind'],unique=d['unique'],allphotos=allphotos,byyear=d.get('byyear',True))
            def prepare():
                global scan
                job.plan(d['src'],d['dst'],d['pairs'],d['encoded'],d['kind'],d['unique'],scan,allphotos,d.get('byyear',True),d.get('policy','normal'),bool(d.get('filedate')))
                if not allphotos and not job.video_only and hasattr(job,'scan'):scan=job.scan
            job.start(prepare)
            return True
        if a.startswith('video'):
            if d.get('id')!=job.s['id']:raise ValueError('Vorschau nicht mehr aktuell.')
            if a=='videoPreview':
                result=job.preview_action(int(d['index']),d['action'],d.get('revision'))
                if d['action']=='remove' and scan is not job.scan:scan=Scan()
                return result
            if a=='videoSelect':
                if d.get('revision')!=job.s.get('revision'):raise ValueError('Bitte Ansicht neu laden.')
                job.select(d['action'],bool(d['flag']),d.get('value'))
                return dict(job.s)
            if a=='videoReport':return job.export()
            if a=='videoRows':
                offset=max(0,int(d['page']))*60
                return dict(rows=job.rows[offset:offset+60],count=len(job.rows))
            if a=='videoMove':
                if job.s['state']!='Vorschau' or not job.s['years']:raise ValueError('Neue Vorschau erforderlich.')
                if job.s.get('deleteCount',0) and d.get('deleteCount')!=job.s['deleteCount']:
                    raise ValueError('Löschanzahl prüfen. Bitte die Vorschau neu laden.')
                if job.allphotos or job.video_only:scan=Scan()
                job.begin(d.get('revision'))
                job.start(job.move)
                return True
        if a=='scan':job=Job()
        if a=='scan':
            if not Path(d['path']).is_absolute(): raise ValueError('Vollständigen Pfad oder Netzwerkpfad eingeben.')
            scan=Scan()
            scan.status['phase']='Startet'
            threading.Thread(target=scan.run,args=(d['path'],d['visual'],d['fresh']),daemon=True).start()
            return True
        if d.get('session')!=scan.session: raise ValueError('Bitte Ansicht aktualisieren.')
        if a in ('tree','treeCSV'):return album.browse(scan,d,a=='treeCSV')
        if a=='report': return report()
        if a=='group':
            groups=scan.groups[d['kind']]
            if not groups:return []
            return groups[min(d['pos'],len(groups)-1)]
        raise ValueError('Unbekannte Aktion')
class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def answer(self,data,typ='application/json',code=200):
        if not isinstance(data,bytes):data=json.dumps(data).encode()
        self.send_response(code)
        self.send_header('Content-Type',typ)
        self.send_header('Content-Length',str(len(data)))
        self.send_header('Cache-Control','no-store')
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header('X-Frame-Options','DENY')
        self.send_header('Content-Security-Policy',"default-src 'self'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; img-src 'self' blob:; frame-ancestors 'none'; base-uri 'none'")
        self.end_headers();self.wfile.write(data)
    def do_GET(self):
        if self.headers.get('Host')!=host or self.path!='/'+token: return self.answer(False,code=403)
        html=Path(__file__).with_name('ui.html').read_text('utf8')
        if os.name=='posix':
            html=html.replace('id="exitLinux" hidden','id="exitLinux"').replace('&#92;&#92;DiskStation&#92;photo','/mnt/NAS/photo')
        for script in ('lang','preferences','icloud'):
            html=html.replace('/*'+script+'*/',Path(__file__).with_name(script+'.js').read_text('utf8'))
        with cleaner.db() as c:row=c.execute("SELECT value FROM settings WHERE name='language'").fetchone()
        html=html.replace('/*locale*/','en' if row==('en',) else 'de')
        self.answer(html.encode('utf8'),'text/html; charset=utf-8')
    def do_POST(self):
        if self.headers.get('Host')!=host or self.headers.get('Origin')!='http://'+host or self.headers.get('X-Fozzy')!=token:
            return self.answer(False,code=403)
        try:
            d=json.loads(self.rfile.read(min(2000000,int(self.headers['Content-Length']))))
            a=self.path[1:]
            if a=='qThumb':
                return self.answer(cleaner.quarantine_thumb(d['id']),'image/jpeg')
            if a=='thumb':
                now=scan
                if d.get('session')!=now.session:raise ValueError()
                return self.answer(thumb(Path(now.items[d['id']]['p']),d.get('second',-1)),'image/jpeg')
            result=api(a,d)
            try:self.answer(result,'text/csv' if a in ('report','videoReport','treeCSV','batchCSV','cloudCSV') else 'application/json')
            finally:
                if a=='updateInstall' and closing:close_for_update()
        except (BrokenPipeError,ConnectionResetError):pass
        except Exception as e:self.answer(str(e),code=400)
