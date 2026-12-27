"""Install pinned vendor files into a fresh staging directory."""
import hashlib, json, os, shutil, sys, tempfile, urllib.request, zipfile
from pathlib import Path

APP = Path(__file__).resolve().parent
LOCK = APP/'wheels.json'
ABI = 'cp%d%d' % sys.version_info[:2]
KEY = ABI + '-' + hashlib.sha256(LOCK.read_bytes()).hexdigest()[:16]

def download(url, digest, size, path):
    from updates import verified
    with verified(lambda:urllib.request.urlopen(url,timeout=90),url,size,('files.pythonhosted.org','api.nuget.org','globalcdn.nuget.org')) as src, path.open('xb') as out:
        while chunk := src.read(1024*1024):
            if out.tell()+len(chunk)>size:raise ValueError('Unexpected file size')
            out.write(chunk)
    with path.open('rb') as f:
        if path.stat().st_size!=size or hashlib.file_digest(f,'sha256').hexdigest()!=digest:
            raise ValueError('SHA-256 mismatch: '+path.name)

def install(folder, progress=print, windows=False):
    selected={}
    for name,spec in json.loads(LOCK.read_text()).items():
        if windows != ('win_amd64' in name):continue
        if '-py3-none-' in name or f'-{ABI}-{ABI}-' in name:selected[name]=spec
    if len(selected)!=6:raise RuntimeError('Unsupported runtime '+ABI)
    libs=folder/'win' if windows else folder/'lib'
    bins=folder/'FFmpeg' if windows else folder/'bin'
    libs.mkdir(exist_ok=True)
    bins.mkdir(exist_ok=True)
    for i,(name,spec) in enumerate(selected.items(),1):
        progress(f'{i}/6 · '+name.split('-')[0])
        path=folder/name
        download(*spec,path)
        with zipfile.ZipFile(path) as z:
            if name.startswith('imageio_ffmpeg-'):
                binary=next(n for n in z.namelist() if '/binaries/ffmpeg-' in n)
                exe=bins/('ffmpeg.exe' if windows else 'ffmpeg')
                with z.open(binary) as src, exe.open('xb') as out:shutil.copyfileobj(src,out)
                exe.chmod(0o755)
            else:
                z.extractall(libs)
                for section in ('platlib','purelib'):
                    for src in libs.glob('*.data/'+section):
                        shutil.copytree(src,libs,dirs_exist_ok=True)
                        shutil.rmtree(src)
        path.unlink()

if __name__=='__main__' and os.name=='nt':
    with tempfile.TemporaryDirectory(dir=APP) as temp:
        stage=Path(temp)
        install(stage,windows=True)
        nuget=stage/'loader.zip'
        download('https://api.nuget.org/v3-flatcontainer/microsoft.web.webview2/1.0.2903.40/microsoft.web.webview2.1.0.2903.40.nupkg',
                 'ef128016dd1e51c59178c827ed5b8aa3322c57afa8675d930f8109505542ad74',8769233,nuget)
        with zipfile.ZipFile(nuget) as z:
            (APP/'WebView2Loader.dll').write_bytes(z.read('build/native/x64/WebView2Loader.dll'))
        for folder in ('win','FFmpeg'):shutil.copytree(stage/folder,APP/folder,dirs_exist_ok=True)
