"""Opt-in GitHub Releases client. Fetch and verify the selected release before handoff."""
import contextlib, ssl, subprocess, urllib.error
import hashlib, json, os, re, threading, urllib.request, urllib.parse, tempfile
from pathlib import Path
APP=Path(__file__).resolve().parent
DATA=APP.parent/'Daten' if os.name=='nt' else Path(os.environ.get('XDG_DATA_HOME') or Path.home()/'.local/share')/'fozzys-media-organizer'
REPO='grimpfl-cloud/Fozzys-Media-Organizer'
SUFFIX='Windows-x64.zip' if os.name=='nt' else 'Linux-x86_64.flatpak'
CURRENT='3.2.0-beta.5'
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
WINDOWS=os.name=='nt'
GH_HOSTS=('release-assets.githubusercontent.com','objects.githubusercontent.com','github.com')
class Redirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        check_url(newurl,GH_HOSTS)
        return super().redirect_request(req,fp,code,msg,headers,newurl)
def check_url(url,hosts):
    u=urllib.parse.urlsplit(url)
    if u.scheme!='https' or u.netloc not in hosts or '\\' in url or any(ord(c)<33 for c in url):
        raise ValueError('Update redirect blocked')

@contextlib.contextmanager
def windows_fetch(url,limit,hosts):
    # Use the OS client, with its normal certificate checks. Inspect every redirect.
    exe=Path(os.environ['SystemRoot'])/'System32'/'curl.exe'
    with tempfile.TemporaryDirectory() as folder:
        path=Path(folder)/'response'
        for i in range(6):
            check_url(url,hosts)
            args=[str(exe),'-q','--silent','--fail','--proto','=https','--globoff',
                  '--connect-timeout','20','--max-time','300','--max-filesize',str(limit),
                  '--user-agent','Fozzys-Media-Organizer/3.2','--output',str(path),
                  '--write-out','%{http_code} %{redirect_url}','--url',url]
            p=subprocess.run(args,capture_output=True,timeout=310,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            if p.returncode:raise OSError('Windows HTTPS '+str(p.returncode))
            status,_,url=p.stdout.decode('utf8').partition(' ')
            if status=='200' and path.stat().st_size<=limit:
                with path.open('rb') as f:yield f
                return
            if status not in ('301','302','303','307','308'):break
            path.unlink(missing_ok=True)
        raise ValueError('Unexpected HTTPS response')

@contextlib.contextmanager
def verified(open_url,url,limit,hosts):
    try:
        stream=open_url()
    except urllib.error.URLError as exc:
        if not WINDOWS or not isinstance(exc.reason,ssl.SSLCertVerificationError):raise
        with contextlib.ExitStack() as stack:
            try:stream=stack.enter_context(windows_fetch(url,limit,hosts))
            except (OSError,ValueError,subprocess.SubprocessError) as err:
                raise ValueError('HTTPS-Verbindung zu '+urllib.parse.urlsplit(url).hostname+
                    ' fehlgeschlagen. Bitte Datum, Uhrzeit und Windows-Zertifikate prüfen. ('+
                    str(exc.reason.verify_message if hasattr(exc.reason,'verify_message') else exc.reason)+')') from err
            yield stream
    else:
        with stream:yield stream

def fetch(url):
    req=urllib.request.Request(url,headers={'User-Agent':'Fozzys-Media-Organizer/3.2'})
    return verified(lambda:urllib.request.build_opener(Redirect()).open(req,timeout=20),url,
                    4*1024**2 if url.startswith('https://api.github.com/') else LIMIT,GH_HOSTS+('api.github.com',))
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
