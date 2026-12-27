"""Start des portablen Windows-Fensters."""
import ctypes as ct
from pathlib import Path
import sys, threading, sqlite3, traceback, os
APP=Path(__file__).resolve().parent
DATA=APP.parent/'Daten'
sys.path.insert(0,str(APP))
kernel=ct.WinDLL('kernel32',use_last_error=True)
kernel.GetModuleHandleW.restype=ct.c_void_p
native=ct.WinDLL('Fozzys Media Organizer.exe',handle=kernel.GetModuleHandleW(None))
msg=ct.windll.user32.MessageBoxW
msg.argtypes=[ct.c_void_p,ct.c_wchar_p,ct.c_wchar_p,ct.c_uint]
def tell(text,mode=16):
    return msg(None,text,'Fozzys Media Organizer 3.2 Beta – Portable',mode)
def migrate(old,db):
    if db.exists() or not old.is_file():return
    if tell('Verlauf der früheren Version gefunden. Einstellungen, Scan-Index und Quarantäneverlauf in den portablen Ordner kopieren?\n\n'+str(old)+'\n\nDie alte Datenbank bleibt erhalten. Medien werden nicht verschoben. Bei Nein beginnt diese Version mit einem leeren Verlauf.',36)!=6:return
    tmp=db.with_suffix('.import')
    tmp.unlink(missing_ok=True)
    from contextlib import closing
    with closing(sqlite3.connect(old.as_uri()+'?mode=ro',uri=True)) as src, closing(sqlite3.connect(tmp)) as dst:
        src.backup(dst)
        if dst.execute('pragma quick_check').fetchone()!=('ok',):raise ValueError('Index beschädigt')
    tmp.rename(db)
def pick():
    buf=ct.create_unicode_buffer(32768)
    native.ChooseFolder(buf,len(buf))
    return buf.value
def main():
    kernel.CreateMutexW.restype=ct.c_void_p
    mutex=kernel.CreateMutexW(None,False,'Local\\FamilienalbumCleanerPortable21')
    if not mutex or ct.get_last_error()==183:
        tell('Bitte nur ein Fenster von Fozzys Media Organizer starten.',64)
        return
    DATA.mkdir(exist_ok=True)
    migrate(Path.home()/'.fozzy-photo-cleaner'/'index.db',DATA/'index.db')
    import start,cleaner
    cleaner.db().close()
    start.pick=pick
    import winupdate,updates
    start.install_update=winupdate.begin
    start.close_for_update=native.CloseForUpdate
    key=os.environ.pop('FMO_START_CHECK','')
    if key:
        start.ready_check=lambda:winupdate.confirm_start(DATA,key,updates.CURRENT)
    CHECK=ct.WINFUNCTYPE(ct.c_int)
    @CHECK
    def busy():
        if not start.lock.acquire(False):return 1
        try:
            if start.cloud.state['busy'] or start.job.running() or start.scan.status['phase'] not in ('Fertig','Bereit','Pausiert','Fehler'):return 1
            start.closing=True
            return 0
        finally:start.lock.release()
    native.ShowAlbum.argtypes=[ct.c_wchar_p]*3+[CHECK]
    with start.ThreadingHTTPServer(('127.0.0.1',0),start.Handler) as server:
        start.host='127.0.0.1:'+str(server.server_port)
        thread=threading.Thread(target=server.serve_forever,daemon=True)
        thread.start()
        try:
            native.ShowAlbum('http://'+start.host+'/'+start.token,str(DATA/'WebView2'),str(APP/'WebView2Loader.dll'),busy)
        finally:
            server.shutdown()
            thread.join()
if __name__=='__main__':
    try:main()
    except Exception as e:
        try:(DATA/'Startfehler.txt').write_text(traceback.format_exc(),encoding='utf-8')
        except OSError:pass
        tell('Start fehlgeschlagen. Bitte in einen beschreibbaren Ordner entpacken.\n\n'+str(e))
