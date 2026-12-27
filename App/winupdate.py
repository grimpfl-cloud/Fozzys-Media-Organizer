"""Portable Windows updates. This file also runs from a private backup folder.
Only replace shipped program files. Media, user settings and runtime stay in place.
"""
import ctypes, hashlib, io, os, re, secrets, shutil, sqlite3, stat, subprocess
import sys, tempfile, time, zipfile
from pathlib import Path

EXE = 'Fozzys Media Organizer.exe'
REQUIRED = {EXE, 'App/updates.py', 'App/winupdate.py', 'App/start.py',
            'App/desktop.py', 'App/ui.html', 'App/preferences.js', 'App/wheels.json'}
MAX = 64 * 1024**2
RULE = re.compile(r'(?:App/[A-Za-z0-9_-]+\.(?:py|js|html|txt)|App/wheels\.json|'
                  r'App/FFmpeg/[A-Za-z0-9_-]+\.txt|docs/[A-Za-z0-9_-]+\.(?:html|md|png|svg)|'
                  r'[A-Za-z0-9_-]+\.md|LICENSE|Liesmich\.txt|Einrichten\.cmd)')
VERSION = re.compile(r'[0-9]+\.[0-9]+\.[0-9]+(?:-beta\.[0-9]+)?')

def regular(path):
    if path.is_symlink() or (os.name=='nt' and path.is_junction()):
        raise ValueError('Verknüpfung im Updatepfad: '+str(path))

def target(root, name):
    parts = name.split('/')
    if name != EXE and not RULE.fullmatch(name):
        raise ValueError('Unzulässiger Paketpfad: '+name)
    if any(p.split('.')[0].upper() in {'CON','AUX','PRN','NUL',*[f'{d}{i}' for d in ('COM','LPT') for i in range(10)]} for p in parts):
        raise ValueError('Reservierter Dateiname')
    path = root
    for part in parts:
        path = path/part
        regular(path)
    if path.exists() and not path.is_file():
        raise ValueError('Dateikonflikt: '+name)
    return path

def unpack(source, digest, version, stage):
    if not VERSION.fullmatch(version):raise ValueError('Version')
    prefix = 'Fozzys-Media-Organizer-'+version+'-Windows-x64/'
    with source.open('rb') as f:raw=f.read(MAX+1)
    if len(raw)>MAX or hashlib.sha256(raw).hexdigest()!=digest:
        raise ValueError('Update SHA-256 mismatch')
    names=set()
    seen=set()
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        files=archive.infolist()
        if len(files)>512 or sum(i.file_size for i in files)>MAX:
            raise ValueError('Paket zu groß')
        for item in files:
            name=item.orig_filename
            if (not name.startswith(prefix) or stat.S_ISLNK(item.external_attr>>16)
                    or name.casefold() in seen or name!=item.filename):
                raise ValueError('Ungültiger ZIP-Eintrag')
            seen.add(name.casefold())
            name=name[len(prefix):]
            out=target(stage,name)
            out.parent.mkdir(parents=True,exist_ok=True)
            with out.open('xb') as f:f.write(archive.read(item))
            names.add(name)
    if not REQUIRED <= names or (stage/EXE).read_bytes()[:2]!=b'MZ':
        raise ValueError('Windows-Paket unvollständig')
    if "CURRENT='"+version+"'" not in (stage/'App/updates.py').read_text('utf8').splitlines():
        raise ValueError('Falsche Paketversion')
    return sorted(names,key=lambda n:(n==EXE,n))

def snapshot(root, backup, names):
    for name in names:
        src=target(root,name)
        if src.exists():
            dest=backup/name
            dest.parent.mkdir(parents=True,exist_ok=True)
            shutil.copy2(src,dest)
    data=root/'Daten'
    dest=backup/'Daten'
    dest.mkdir(parents=True,exist_ok=True)
    if (data/'updates.json').is_file():shutil.copy2(data/'updates.json',dest)
    if (data/'index.db').exists():
        from contextlib import closing
        with closing(sqlite3.connect((data/'index.db').as_uri()+'?mode=ro',uri=True)) as src, closing(sqlite3.connect(dest/'index.db')) as out:
            src.backup(out)

def stage_update(root,source,digest,version,current):
    parent=root/'Daten'/'Updates'
    regular(root/'Daten')
    regular(parent)
    parent.mkdir(parents=True,exist_ok=True)
    work=Path(tempfile.mkdtemp(prefix='Backup-'+current+'-',dir=parent))
    try:
        stage=work/'new'
        names=unpack(source,digest,version,stage)
        if (stage/'App/wheels.json').read_bytes()!=(root/'App/wheels.json').read_bytes():
            raise ValueError('Neue Laufzeit erforderlich. Bitte ZIP herunterladen und separat einrichten.')
        for name in names:
            if name.endswith('.py'):compile((stage/name).read_bytes(),name,'exec')
        snapshot(root,work/'previous',names)
        return work
    except Exception:
        shutil.rmtree(work,ignore_errors=True)
        raise

def replace(src,dest):
    dest.parent.mkdir(parents=True,exist_ok=True)
    for i in range(30):
        try:
            os.replace(src,dest)
            return
        except PermissionError:
            if i==29:raise
            time.sleep(.2)

class RestoreError(RuntimeError):pass

def apply(root,work,names,launch):
    changed=[]
    try:
        for name in names:
            dest=target(root,name)
            src=work/'new'/name
            if dest.exists() and dest.read_bytes()==src.read_bytes():continue
            if dest.exists() != (work/'previous'/name).exists():
                raise RuntimeError('Programmdateien wurden geändert: '+name)
            replace(src,dest)
            changed.append(name)
        launch()
    except Exception as original:
        errors=[]
        for name in reversed(changed):
            old=work/'previous'/name
            try:
                dest=target(root,name)
                if old.exists():
                    tmp=work/'restore'
                    shutil.copy2(old,tmp)
                    replace(tmp,dest)
                else:dest.unlink()
            except Exception as exc:errors.append(str(exc))
        if errors:raise RestoreError('Wiederherstellung unvollständig: '+' / '.join(errors)) from original
        raise

def launch_checked(root,version,timeout=75):
    key=secrets.token_hex(16)
    marker=root/'Daten'/('ready-'+key)
    child=subprocess.Popen([str(root/EXE)],cwd=root,env=dict(os.environ,FMO_START_CHECK=key))
    try:
        deadline=time.monotonic()+timeout
        while time.monotonic()<deadline and child.poll() is None:
            if marker.exists() and marker.read_text('ascii')==version:
                marker.unlink()
                return
            time.sleep(.2)
        raise RuntimeError('Die neue Oberfläche konnte nicht gestartet werden.')
    except Exception:
        # The child blocks media actions until the successful handshake.
        if child.poll() is None:child.terminate()
        child.wait(timeout=10)
        raise

def confirm_start(data,key,version):
    if not re.fullmatch('[a-f0-9]{32}',key):raise ValueError('Startup token')
    marker=data/('ready-'+key)
    tmp=marker.with_suffix('.tmp')
    tmp.write_text(version,'ascii')
    tmp.replace(marker)
    for _ in range(150):
        if not marker.exists():return
        time.sleep(.1)
    raise TimeoutError('Update-Bestätigung fehlt')

def wait_parent(pid):
    k=ctypes.WinDLL('kernel32',use_last_error=True)
    k.OpenProcess.restype=ctypes.c_void_p
    handle=k.OpenProcess(0x100000,False,pid)
    if not handle:
        if ctypes.get_last_error()==87:return
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        if k.WaitForSingleObject(ctypes.c_void_p(handle),60000)!=0:
            raise TimeoutError('Die alte Anwendung läuft noch.')
    finally:k.CloseHandle(ctypes.c_void_p(handle))

def install(work,source,digest,version,pid):
    root=work.parents[2]
    wait_parent(pid)
    # Revalidate the exact release after handoff. No command file from the ZIP runs.
    try:
        shutil.rmtree(work/'new')
        names=unpack(source,digest,version,work/'new')
        apply(root,work,names,lambda:launch_checked(root,version))
    except Exception as exc:
        if not isinstance(exc,RestoreError):
            subprocess.Popen([str(root/EXE)],cwd=root)
        raise
    shutil.rmtree(work/'new',ignore_errors=True)

def begin(tag):
    import updates
    if not isinstance(tag,str) or not updates.version(tag) or updates.version(tag)<=updates.version(updates.CURRENT):
        raise ValueError('Keine neuere Version')
    root=updates.APP.parent
    regular(updates.DATA)
    regular(updates.DATA/'Updates')
    info=updates.check(download=tag)
    source=Path(info['path'])
    version=tag.removeprefix('v')
    work=stage_update(root,source,info['digest'],version,updates.CURRENT)
    worker=subprocess.Popen([str(root/'App/win/pythonw.exe'),'-B',str(work/'previous/App/winupdate.py'),
                      str(source),info['digest'],version,str(os.getpid())],cwd=root)
    for _ in range(150):
        if worker.poll() is not None:break
        if (work/'active').is_file():return work
        time.sleep(.1)
    if worker.poll() is None:worker.terminate()
    raise RuntimeError('Update-Hilfsprogramm konnte nicht starten.')

if __name__=='__main__':
    work=Path(__file__).resolve().parents[2]
    try:
        source,digest,version,pid=sys.argv[1:]
        (work/'active').touch()
        install(work,Path(source),digest,version,int(pid))
    except Exception as exc:
        ctypes.windll.user32.MessageBoxW(None,'Update fehlgeschlagen / Update failed\n'+str(exc)+'\nBackup: '+str(work),'Fozzys Media Organizer',16)
