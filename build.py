"""Build the portable Windows x64 test package from reviewed source and hashed inputs."""
import hashlib,os,re,sys,shutil,subprocess,urllib.request,zipfile,tempfile,json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
APP=ROOT/'App'
sys.path.insert(0,str(APP))
import updates
NAME='Fozzys-Media-Organizer-'+updates.CURRENT+'-Windows-x64'
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def get(folder,name,url,want):
    path=folder/name
    if not path.exists():urllib.request.urlretrieve(url,path)
    if sha(path)!=want:raise ValueError('Unexpected SHA-256 for '+name)
    return zipfile.ZipFile(path)
def build(cache,out):
    base=out/NAME
    a=base/'App'
    win=a/'win'
    ff=a/'FFmpeg'
    cache.mkdir(parents=True,exist_ok=True)
    win.mkdir(parents=True)
    ff.mkdir()
    for pat in ('*.py','wheels.json','*.html','*.js','*.c','*.ico','*.rc','WebView2-*.txt'):
        for file in APP.glob(pat):shutil.copy(file,a)
    for file in (APP/'FFmpeg').glob('*.txt'):shutil.copy(file,ff)
    for name in ['README.md','CHANGELOG.md','LICENSE','THIRD_PARTY.md','SECURITY.md','Liesmich.txt']:
        shutil.copy(ROOT/name,base)
    shutil.copytree(ROOT/'docs',base/'docs')
    for name in ['requirements.txt','build.py']:shutil.copy(ROOT/name,base)
    if os.getenv('GITHUB_REPOSITORY'):
        (a/'repository.txt').write_text(updates.repository(os.environ['GITHUB_REPOSITORY']),'utf8')
    with get(cache,'embed31.zip','https://www.python.org/ftp/python/3.12.10/python-3.12.10-embed-amd64.zip','4acbed6dd1c744b0376e3b1cf57ce906f9dc9e95e68824584c8099a63025a3c3') as z:z.extractall(win)
    (win/'python312._pth').write_text('python312.zip\n.\n..\n',encoding='ascii')
    with tempfile.TemporaryDirectory() as work:
        work=Path(work)
        with get(cache,'wv.zip','https://api.nuget.org/v3-flatcontainer/microsoft.web.webview2/1.0.2903.40/microsoft.web.webview2.1.0.2903.40.nupkg','ef128016dd1e51c59178c827ed5b8aa3322c57afa8675d930f8109505542ad74') as z:
            (a/'WebView2Loader.dll').write_bytes(z.read('build/native/x64/WebView2Loader.dll'))
            (work/'WebView2.h').write_bytes(z.read('build/native/include/WebView2.h').replace(b'EventToken.h',b'eventtoken.h'))
        zig=[sys.executable,'-m','ziglang']
        subprocess.run(zig+['rc','/fo','fox.res','fox.rc'],cwd=a,check=True)
        subprocess.run(zig+['cc','-target','x86_64-windows-gnu','-I'+str(work),'-O2','-s','-Wno-incompatible-pointer-types','-Wno-ignored-attributes','-Wl,--subsystem,windows','desktop.c','fox.res','-lole32','-luuid','-lgdi32','-luser32','-o',str(base/'Fozzys Media Organizer.exe')],cwd=a,check=True)
        (a/'fox.res').unlink()
    wheels=cache/'wheels31'
    subprocess.run([sys.executable,'-m','pip','download','--no-deps','--only-binary=:all:','--require-hashes','--platform','win_amd64','--python-version','312','--implementation','cp','--abi','cp312','-d',str(wheels),'-r',str(ROOT/'requirements.txt')],check=True)
    required={line.split('sha256:')[1].strip() for line in (ROOT/'requirements.txt').read_text().splitlines()}
    for wheel in wheels.glob('*.whl'):
        digest=sha(wheel)
        if digest not in required:continue
        required.remove(digest)
        with zipfile.ZipFile(wheel) as z:
            if wheel.name.startswith('imageio_ffmpeg-'):
                (ff/'ffmpeg.exe').write_bytes(z.read(next(n for n in z.namelist() if n.endswith('.exe'))))
            else:
                z.extractall(win)
                for section in ('platlib','purelib'):
                    for src in win.glob('*.data/'+section):
                        shutil.copytree(src,win,dirs_exist_ok=True)
                        shutil.rmtree(src)
    if not list(win.glob('libheif-*.dll')):raise ValueError('Missing HEIF runtime')
    if required:raise ValueError('Missing wheel')
    if os.name=='nt':
        subprocess.run([str(win/'python.exe'),'-B','-c','import start,rawpy,pillow_heif,pymediainfo,safety,updates,ssl; assert pymediainfo.MediaInfo.can_parse()'],check=True,cwd=a)
        subprocess.run([str(ff/'ffmpeg.exe'),'-version'],check=True)
    (base/'MANIFEST.sha256').write_text(''.join(sha(p)+'  '+p.relative_to(base).as_posix()+'\n' for p in sorted(base.rglob('*')) if p.is_file()),encoding='utf8')
    archive=Path(shutil.make_archive(str(base),'zip',out,NAME))
    archive.with_suffix('.zip.sha256').write_text(sha(archive)+'  '+archive.name+'\n')
if __name__=='__main__':build(ROOT/'.cache',ROOT/'dist')
