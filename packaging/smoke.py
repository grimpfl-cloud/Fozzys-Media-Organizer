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
    runtime.install(path)
    sys.path.insert(0,str(path/'lib'))
    import start,rawpy,pillow_heif,pymediainfo
    assert pymediainfo.MediaInfo.can_parse()
    start.cleaner.db().close()
    subprocess.run([str(path/'bin'/'ffmpeg'),'-version'],check=True)
