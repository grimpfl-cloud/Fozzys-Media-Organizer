"""Run inside the installed Flatpak with disposable data."""
import ctypes, os, sys, tempfile, subprocess
from pathlib import Path
import runtime
import linux
linux.gtk_init()
window=linux.dialog("Test",0)
linux.gtk.gtk_widget_destroy(window)
for lib in ['libgtk-3.so.0','libgio-2.0.so.0']:ctypes.CDLL(lib)
with tempfile.TemporaryDirectory() as temp:
    path=Path(temp)
    os.environ['XDG_DATA_HOME']=temp
    linux.updates.DATA=path/"data"
    runtime.install(path)
    sys.path.insert(0,str(path/'lib'))
    import start,rawpy,pillow_heif,pymediainfo
    assert pymediainfo.MediaInfo.can_parse()
    start.cleaner.db().close()
    subprocess.run([str(path/'bin'/'ffmpeg'),'-version'],check=True)
    # Exercise the real loopback server and lock. Only the desktop browser is mocked.
    import urllib.request, threading
    from unittest.mock import patch
    opened=[]
    def open_tab(url):
        opened.append(url)
        assert len(opened)<=2
        with urllib.request.urlopen(url,timeout=5) as response:
            assert b'id="exitLinux"' in response.read()
        if len(opened)==1:
            linux.main()
        else:
            assert start.api('quit',{})
    with patch.object(linux,'prepare'), patch.object(linux,'launch',open_tab), patch.object(linux,'dialog',side_effect=AssertionError('unexpected dialog')):
        timer=threading.Timer(12,lambda:start.shutdown())
        timer.start()
        try:linux.main()
        finally:timer.cancel()
    assert len(opened)==2 and opened[0]==opened[1]
    print('Direct start, session reuse and quit passed')
