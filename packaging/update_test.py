"""Integration test for the Windows portable helper. Run only on an isolated CI install."""
from pathlib import Path
import tempfile, hashlib, subprocess, sys, os, time, zipfile

base=Path(__file__).resolve().parents[1]
root=next((base/'check').glob('Fozzys-*-Windows-x64'))
sys.path.insert(0,str(root/'App'))
import updates,winupdate as w
source=base/'public'/(root.name+'.zip')
assert root.resolve().parent==base/'check' and not (root/'Daten').exists()
digest=hashlib.sha256(source.read_bytes()).hexdigest()
version=updates.CURRENT
work=w.stage_update(root,source,digest,version,'ci')
assert (work/'new'/w.EXE).read_bytes()==(root/w.EXE).read_bytes()
# Exercise the compiled EXE, embedded Python and readiness handshake without
# depending on WebView2 being installed on the headless Windows runner.
with tempfile.TemporaryDirectory() as temp:
    simulated=Path(temp)/'test.zip'
    with zipfile.ZipFile(source) as src,zipfile.ZipFile(simulated,'w') as dst:
        for name in src.namelist():
            contents=src.read(name)
            if name.endswith('/App/desktop.py'):
                contents=b"""import os,updates,winupdate
kernel=winupdate.ctypes.WinDLL('kernel32')
kernel.GetModuleHandleW.restype=winupdate.ctypes.c_void_p
assert hasattr(winupdate.ctypes.WinDLL('Fozzys Media Organizer.exe',handle=kernel.GetModuleHandleW(None)),'CloseForUpdate')
winupdate.confirm_start(updates.DATA,os.environ['FMO_START_CHECK'],updates.CURRENT)
"""
            dst.writestr(name,contents)
    sha=hashlib.sha256(simulated.read_bytes()).hexdigest()
    staged=w.stage_update(root,simulated,sha,version,'ci')
    parent=subprocess.Popen([sys.executable,'-c','import time;time.sleep(2)'])
    proc=subprocess.Popen([str(root/'App/win/pythonw.exe'),'-B',
                          str(staged/'previous/App/winupdate.py'),str(simulated),sha,version,str(parent.pid)],cwd=root)
    parent.wait(timeout=10)
    assert proc.wait(timeout=30)==0
    assert not (staged/'new').exists()
    assert (root/'App/desktop.py').read_bytes()!= (staged/'previous/App/desktop.py').read_bytes()
    print('Windows handoff and EXE restart handshake passed')
