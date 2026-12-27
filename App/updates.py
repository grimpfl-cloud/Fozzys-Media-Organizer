"""Opt-in GitHub Releases client. Fetch and verify the selected release before handoff."""
import hashlib, json, os, re, threading, urllib.request, urllib.parse, tempfile
from pathlib import Path
APP=Path(__file__).resolve().parent
DATA=APP.parent/'Daten' if os.name=='nt' else Path(os.environ.get('XDG_DATA_HOME') or Path.home()/'.local/share')/'fozzys-media-organizer'
REPO='grimpfl-cloud/Fozzys-Media-Organizer'
SUFFIX='Windows-x64.zip' if os.name=='nt' else 'Linux-x86_64.flatpak'
CURRENT='3.2.0-beta.4'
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
    try:cfg=json.loads(p.read_text('utf8'))
    except (OSError,ValueError):cfg={}
    if not isinstance(cfg,dict):cfg={}
    return dict(repo=REPO,auto=cfg.get('auto') is True,channel='stable' if cfg.get('channel')=='stable' else 'beta',installed=CURRENT)
def save(d):
    channel=d.get('channel','beta')
    if channel not in ('stable','beta'):raise ValueError('Update channel')
    with gate:
        DATA.mkdir(parents=True,exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=DATA,delete=False,mode='w') as f:
            json.dump(dict(channel=channel,auto=d['auto'] is True),f)
        os.replace(f.name,DATA/'updates.json')
    return True
class Redirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        u=urllib.parse.urlsplit(newurl)
        if u.scheme!='https' or u.netloc not in ('release-assets.githubusercontent.com','objects.githubusercontent.com','github.com'):
            raise ValueError('Update redirect blocked')
        return super().redirect_request(req,fp,code,msg,headers,newurl)
def fetch(url):
    return urllib.request.build_opener(Redirect()).open(urllib.request.Request(url,headers={'User-Agent':'Fozzys-Media-Organizer/3.2'}),timeout=20)
def check(automatic=False,download=None):
    with gate:
        cfg=settings()
        if automatic and not cfg['auto']:return {}
        repo=REPO
        if automatic and download is not None:raise ValueError('Manual download only')
        with fetch('https://api.github.com/repos/'+repo+'/releases?per_page=30') as f:
            releases=json.loads(f.read(4*1024**2))
        for rel in sorted(releases,key=lambda x:version(x['tag_name']),reverse=True):
            tag=rel['tag_name']
            if rel['draft'] or version(tag)<=version(CURRENT):continue
            if cfg['channel']=='stable' and (rel.get('prerelease') or '-beta.' in tag):continue
            if download is not None and tag!=download:continue
            for asset in rel['assets']:
                name='Fozzys-Media-Organizer-'+tag.lstrip('v')+'-'+SUFFIX
                if asset['name']!=name:continue
                digest=asset.get('digest') or ''
                if not re.fullmatch('sha256:[a-f0-9]{64}',digest) or not 0<asset['size']<=LIMIT:
                    raise ValueError('Missing SHA-256 or invalid package size')
                if download is None:return dict(tag=tag,notes=(rel.get('body') or '')[:8000],size=asset['size'])
                folder=DATA/'Updates'
                folder.mkdir(parents=True,exist_ok=True)
                dest=folder/name
                if dest.exists():
                    with dest.open('rb') as current:actual=hashlib.file_digest(current,'sha256').hexdigest()
                    if dest.stat().st_size!=asset['size'] or actual!=digest[7:]:
                        raise ValueError('Update file conflict')
                    return dict(tag=tag,path=str(dest),digest=digest[7:])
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
                    return dict(tag=tag,path=str(dest),digest=digest[7:])
                finally:
                    if tmp:tmp.unlink(missing_ok=True)
        if download is not None:raise ValueError('Release unavailable')
        return dict(tag='')
