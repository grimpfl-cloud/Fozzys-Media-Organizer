"""Preserve Windows file creation and write times on cross-volume transfers."""
import ctypes as c
from ctypes import wintypes as w
def times(path,values=None):
    k=c.WinDLL('kernel32',use_last_error=True)
    open_file=k.CreateFileW
    open_file.argtypes=[w.LPCWSTR,w.DWORD,w.DWORD,c.c_void_p,w.DWORD,w.DWORD,w.HANDLE]
    open_file.restype=w.HANDLE
    close=k.CloseHandle
    close.argtypes=[w.HANDLE]
    handle=open_file(str(path),128 if values is None else 256,7,None,3,0,None)
    if handle==c.c_void_p(-1).value:raise c.WinError(c.get_last_error())
    try:
        fn=k.GetFileTime if values is None else k.SetFileTime
        fn.argtypes=[w.HANDLE]+[c.POINTER(w.FILETIME)]*3
        vals=tuple(w.FILETIME() for _ in range(3)) if values is None else values
        if not fn(handle,*(c.byref(x) for x in vals)):raise c.WinError(c.get_last_error())
        return vals
    finally:close(handle)
def apply(path,values):
    times(path,values)
    actual=times(path)
    if any(bytes(actual[i])!=bytes(values[i]) for i in (0,2)):
        raise OSError('Ziel unterstützt Erstellungs- oder Änderungszeit nicht exakt. Quelle bleibt erhalten.')
