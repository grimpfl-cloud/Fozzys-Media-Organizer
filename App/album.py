"""Media inventory for the local storage browser."""
from pathlib import Path
from collections import Counter
import csv, io

def index(scan):
    mapping={x['id']:(i,len(g)-1,j>0) for i,g in enumerate(scan.groups[0]) for j,x in enumerate(g)}
    files=[]
    tracking=scan.status['phase']=='Speicherübersicht erstellen'
    for i,x in enumerate(scan.items):
        if tracking and i%250==0:
            if scan.stop.is_set():raise InterruptedError()
            scan.status.update(done=i,current=x['p'])
        if x['gone']:continue
        p=Path(x['p'])
        group,copies,extra=mapping.get(x['id'],(-1,0,False))
        files.append(dict(name=p.name,path=str(p),parent=str(p.parent),n=x['n'],dup=copies,
             saved=x['n'] if extra else 0,count=1,group=group,video=x['v'],qt=x.get('qt',''),folder=False))
    scan.inventory=files
    scan.status['copies']=sum(len(g)-1 for g in scan.groups[0])
    scan.status['root']=str(scan.root)
    for video,field,bfield in [(True,'videos','vbytes'),(False,'photos','pbytes')]:
        scan.status[field]=sum(f['video']==video and not f['qt'] for f in files)
        scan.status[bfield]=sum(f['n'] for f in files if f['video']==video and not f['qt'])
    scan.status['count']=len(files)

def browse(scan,d,export=False):
    if scan.status['phase']!='Fertig':raise ValueError('Bitte zuerst scannen.')
    if scan.inventory is None:index(scan)
    root=scan.root
    base=Path(d.get('base') or root)
    if not base.is_relative_to(root):base=root
    view=d.get('view','tree')
    kind=d.get('filter','all')
    files=[f for f in scan.inventory if kind=='all' or (kind=='qt' and f['qt']) or (kind in ('photo','video') and not f['qt'] and (kind=='video')==f['video'])]
    total=sum(f['n'] for f in files)
    if view=='tree':
        rows=[]
        folders={}
        for f in files:
            if f['parent']==str(base):
                rows.append(f)
                continue
            p=Path(f['path'])
            if not p.is_relative_to(base):continue
            name=p.parts[len(base.parts)]
            folder=folders.setdefault(name,dict(name=name,path=str(base/name),n=0,count=0,dup=0,saved=0,folder=True,group=-1))
            folder['n']+=f['n']
            folder['count']+=1
            folder['dup']+=int(f['saved']>0)
            folder['saved']+=f['saved']
        rows.extend(folders.values())
        total=sum(r['n'] for r in rows)
    elif view=='groups':
        groups={}
        for f in files:
            if f['group']<0 or f['group'] in groups:continue
            groups[f['group']]=dict(f,count=f['dup']+1,saved=f['n']*f['dup'])
        rows=list(groups.values())
    else: rows=files
    key=d.get('sort','n')
    if key not in ('n','count','dup','saved','name'):raise ValueError('Sortierspalte unbekannt')
    rows.sort(key=lambda f:f['name'].casefold() if key=='name' else f[key],reverse=d.get('desc',True))
    if export:
        out=io.StringIO()
        w=csv.writer(out,delimiter=';')
        w.writerow(['Pfad','Typ','Bytes','Dateien','Duplikate','Zusätzliche Bytes'])
        for r in rows:w.writerow([r['path'],'Ordner' if r['folder'] else ('Live Photo / QT' if r.get('qt') else 'Video' if r['video'] else 'Foto'),r['n'],r['count'],r['dup'],r['saved']])
        return out.getvalue().encode('utf-8-sig')
    page=min(max(0,int(d.get('page',0))),max(0,(len(rows)-1)//80))
    return dict(base=str(base),up=str(base.parent) if base!=root else '',total=total,page=page,
                rows=rows[page*80:page*80+80],count=len(rows),maxn=max((f['n'] for f in rows),default=1))
