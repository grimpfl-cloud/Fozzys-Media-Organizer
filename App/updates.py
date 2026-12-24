"""Opt-in GitHub Releases client. Stage a verified ZIP, never execute a download."""
import hashlib, json, os, re, threading, urllib.request, urllib.parse, tempfile
from pathlib import Path
APP=Path(__file__).resolve().parent
DATA=APP.parent/'Daten'
CURRENT='3.1.0-beta.2'
LIMIT=350*1024**2
gate=threading.Lock()
def version(tag):
    m=re.fullmatch(r'v?(\d+)\.(\d+)\.(\d+)(?:-beta\.(\d+))?',tag)
    if not m:return ()
    return (*map(int,m.groups()[:3]),int(m[4] is None),int(m[4] or 0))
def repository(value):
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9-]{0,38}/[A-Za-z0-9][A-Za-z0-9_.-]{0,99}',value):
        raise ValueError('GitHub · owner/repository')
    return value
def settings():
    p=DATA/'updates.json'
    if p.exists():return json.loads(p.read_text('utf8'))
    f=APP/'repository.txt'
    return dict(repo=f.read_text('utf8').strip() if f.exists() else '',auto=False)
def save(d):
    repo=d['repo'].strip()
    if repo or d['auto']:repository(repo)
    with gate:
        DATA.mkdir(exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=DATA,delete=False,mode='w') as f:
            json.dump(dict(repo=repo,auto=d['auto'] is True),f)
        os.replace(f.name,DATA/'updates.json')
    return True
class Redirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        u=urllib.parse.urlsplit(newurl)
        if u.scheme!='https' or u.netloc not in ('release-assets.githubusercontent.com','objects.githubusercontent.com','github.com'):
            raise ValueError('Update redirect blocked')
        return super().redirect_request(req,fp,code,msg,headers,newurl)
def fetch(url):
    return urllib.request.build_opener(Redirect()).open(urllib.request.Request(url,headers={'User-Agent':'Fozzys-Media-Organizer/3.1'}),timeout=20)
def check(automatic=False):
    with gate:
        cfg=settings()
        if automatic and not cfg['auto']:return {}
        repo=repository(cfg['repo'])
        with fetch('https://api.github.com/repos/'+repo+'/releases?per_page=30') as f:
            releases=json.loads(f.read(4*1024**2))
        for rel in sorted(releases,key=lambda x:version(x['tag_name']),reverse=True):
            tag=rel['tag_name']
            if rel['draft'] or version(tag)<=version(CURRENT):continue
            for asset in rel['assets']:
                name='Fozzys-Media-Organizer-'+tag.lstrip('v')+'-Windows-x64.zip'
                if asset['name']!=name:continue
                digest=asset.get('digest') or ''
                if not re.fullmatch('sha256:[a-f0-9]{64}',digest) or not 0<asset['size']<=LIMIT:
                    raise ValueError('Missing SHA-256 or invalid package size')
                folder=DATA/'Updates'
                folder.mkdir(parents=True,exist_ok=True)
                dest=folder/name
                if dest.exists():
                    with dest.open('rb') as current:actual=hashlib.file_digest(current,'sha256').hexdigest()
                    if dest.stat().st_size!=asset['size'] or actual!=digest[7:]:
                        raise ValueError('Update ZIP conflict')
                    return dict(tag=tag,path=str(dest))
                url='https://github.com/'+repo+'/releases/download/'+tag+'/'+name
                tmp=None
                try:
                    h=hashlib.sha256()
                    with fetch(url) as src,tempfile.NamedTemporaryFile(dir=folder,delete=False) as out:
                        tmp=Path(out.name)
                        while block:=src.read(1024**2):
                            if out.tell()+len(block)>asset['size']:raise ValueError('Update too large')
                            h.update(block);out.write(block)
                        if out.tell()!=asset['size'] or h.hexdigest()!=digest[7:]:raise ValueError('Update SHA-256 mismatch')
                    from cleaner import move_no_replace
                    move_no_replace(tmp,dest)
                    return dict(tag=tag,path=str(dest))
                finally:
                    if tmp:tmp.unlink(missing_ok=True)
        return dict(tag='')
