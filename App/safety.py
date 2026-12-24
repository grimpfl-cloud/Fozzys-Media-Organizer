"""Last gate before removing an original. Only use with validated plan paths."""
import hashlib, os
from contextlib import contextmanager

@contextmanager
def locked(path,delete=False):
    if os.name!='nt':
        with path.open('rb') as stream:yield stream
        return
    import ctypes as c, msvcrt
    from ctypes import wintypes as w
    k=c.WinDLL('kernel32',use_last_error=True)
    create=k.CreateFileW
    create.argtypes=[w.LPCWSTR,w.DWORD,w.DWORD,c.c_void_p,w.DWORD,w.DWORD,w.HANDLE]
    create.restype=w.HANDLE
    # Read sharing only. Deny concurrent writers and renames. Never follow a final reparse point.
    h=create(str(path),0x80000000|(0x10000 if delete else 0),1,None,3,0x00200000,None)
    if h==c.c_void_p(-1).value:raise c.WinError(c.get_last_error())
    try:fd=msvcrt.open_osfhandle(h,os.O_RDONLY|os.O_BINARY)
    except BaseException:
        k.CloseHandle(w.HANDLE(h))
        raise
    with os.fdopen(fd,'rb') as stream:yield stream

def discard(file,path):
    if os.name!='nt':
        path.unlink()
        return
    import ctypes as c,msvcrt
    from ctypes import wintypes as w
    fn=c.WinDLL('kernel32',use_last_error=True).SetFileInformationByHandle
    fn.argtypes=[w.HANDLE,c.c_int,c.c_void_p,w.DWORD]
    flag=w.BOOL(1)
    if not fn(msvcrt.get_osfhandle(file.fileno()),4,c.byref(flag),c.sizeof(flag)):
        raise c.WinError(c.get_last_error())

def remove_copy(p,to,digest,meter=None,stop=None,check_pairs=True):
    from cleaner import cleanpath
    from quicktime import base,STILLS
    from cleaner import VIDEO
    from videos import identity
    before=identity(p),identity(to)
    if os.path.samefile(p,to) or p.stat().st_nlink>1:raise ValueError('Hardlink · Quelle bleibt erhalten')
    def verify(stream,path,expected):
        cleanpath(path)
        st=os.fstat(stream.fileno())
        if not os.path.samestat(st,path.stat()) or identity(path)!=expected:
            raise ValueError('Datei geändert')
    with locked(to) as other,locked(p,True) as src:
        verify(src,p,before[0]);verify(other,to,before[1])
        h=hashlib.sha256()
        while True:
            if stop and stop.is_set():raise InterruptedError('Abgebrochen')
            data=src.read(1024**2)
            if data!=other.read(1024**2):raise ValueError('Inhalt nicht mehr identisch')
            if not data:break
            h.update(data)
            if meter:meter.add(read=len(data))
        if h.hexdigest()!=digest:raise ValueError('Datei geändert')
        if check_pairs:
            for file in (p,to):
                suffix=file.suffix[1:].lower()
                blocked=STILLS if suffix in VIDEO else VIDEO if suffix in STILLS else set()
                if any(base(n)==base(file.name) and os.path.splitext(n)[1][1:].lower() in blocked
                       for n in os.listdir(file.parent)):raise ValueError('Mögliches Live Photo')
        verify(src,p,before[0]);verify(other,to,before[1])
        if stop and stop.is_set():raise InterruptedError('Abgebrochen')
        discard(src,p)

def purge_checked(path,expected,digest,meter,stop):
    from videos import validate
    validate(path,expected)
    with locked(path,True) as src:
        h=hashlib.sha256()
        while data:=src.read(1024**2):
            if stop.is_set():raise InterruptedError('Abgebrochen')
            h.update(data)
            meter.add(read=len(data))
        validate(path,expected)
        if stop.is_set() or h.hexdigest()!=digest or not os.path.samestat(os.fstat(src.fileno()),path.stat()):
            raise ValueError('Eintrag verändert')
        discard(src,path)
