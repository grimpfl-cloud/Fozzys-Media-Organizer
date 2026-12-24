"""Linux desktop controller. The local browser session ends with the controller."""
import ctypes as c
import fcntl, os, subprocess, sys, tempfile, threading, time
from pathlib import Path
import runtime, updates

def launch(uri):
    gio=c.CDLL('libgio-2.0.so.0')
    if not gio.g_app_info_launch_default_for_uri(uri.encode(),None,None):
        raise RuntimeError('Kein Standardprogramm gefunden · '+uri)

def gtk_init():
    global gtk
    gtk=c.CDLL('libgtk-3.so.0')
    gtk.gtk_message_dialog_new.restype=c.c_void_p
    gtk.gtk_file_chooser_dialog_new.restype=c.c_void_p
    gtk.gtk_file_chooser_get_filename.restype=c.c_char_p
    if not gtk.gtk_init_check(None,None):raise RuntimeError('Grafische Sitzung erforderlich')

def dialog(text,buttons=1):
    w=c.c_void_p(gtk.gtk_message_dialog_new(None,0,0,buttons,b'%s',text.encode()))
    gtk.gtk_window_set_title(w,b'Fozzys Media Organizer')
    return w

def message(text,buttons=1):
    w=dialog(text,buttons)
    result=gtk.gtk_dialog_run(w)
    gtk.gtk_widget_destroy(w)
    return result

def choose():
    w=c.c_void_p(gtk.gtk_file_chooser_dialog_new(b'Ordner / Folder',None,2,b'Cancel',-6,b'OK',-3,None))
    gtk.gtk_file_chooser_set_local_only(w,1)
    if gtk.gtk_dialog_run(w)==-3:
        value=gtk.gtk_file_chooser_get_filename(w)
        if value:sys.stdout.buffer.write(value)
    gtk.gtk_widget_destroy(w)

def prepare():
    target=updates.DATA/runtime.KEY
    if not target.is_dir():
        if message('Einmalig sechs Medienpakete von files.pythonhosted.org laden?\nDie App prüft die SHA-256-Werte. Danach funktioniert sie offline.\n\nDownload six verified media packages for offline use?',4)!=-8:
            raise SystemExit
        with tempfile.TemporaryDirectory(dir=updates.DATA) as tmp:
            work=Path(tmp)/'runtime'
            work.mkdir()
            w=dialog('Download …',0)
            gtk.gtk_window_set_deletable(w,0)
            gtk.gtk_widget_show_all(w)
            status=['Download …']
            errors=[]
            def run():
                try:runtime.install(work,status.append)
                except Exception as exc:errors.append(exc)
            t=threading.Thread(target=run)
            t.start()
            while t.is_alive():
                gtk.gtk_window_set_title(w,status[-1].encode())
                while gtk.gtk_events_pending():gtk.gtk_main_iteration()
                t.join(.15)
            gtk.gtk_widget_destroy(w)
            if errors:raise errors[0]
            work.rename(target)
    sys.path.insert(0,str(target/'lib'))
    os.environ['PATH']=str(target/'bin')+':'+os.environ['PATH']

def main():
    updates.DATA.mkdir(mode=0o700,parents=True,exist_ok=True)
    guard=(updates.DATA/'session.lock').open('a')
    try:fcntl.flock(guard,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError:
        message('Bereits geöffnet · Already running')
        return
    prepare()
    import start
    start.cleaner.db().close()
    stop=threading.Event()
    start.shutdown=stop.set
    start.pick=lambda:os.fsdecode(subprocess.check_output([sys.executable,__file__,'pick']))
    with start.ThreadingHTTPServer(('127.0.0.1',0),start.Handler) as server:
        start.host='127.0.0.1:'+str(server.server_port)
        url='http://'+start.host+'/'+start.token
        thread=threading.Thread(target=server.serve_forever,daemon=True)
        thread.start()
        try:
            launch(url)
            w=dialog('Die App läuft im Browser.\nThe app is running in your browser.',0)
            gtk.gtk_dialog_add_button(w,b'Browser',1)
            gtk.gtk_dialog_add_button(w,b'Beenden / Quit',2)
            result=[]
            @c.CFUNCTYPE(None,c.c_void_p,c.c_int,c.c_void_p)
            def response(widget,code,user):result.append(code)
            gtk.g_signal_connect_data(w,b'response',response,None,None,0)
            gtk.gtk_window_set_deletable(w,0)
            gtk.gtk_widget_show_all(w)
            while not stop.is_set():
                while gtk.gtk_events_pending():gtk.gtk_main_iteration()
                if result:
                    if result.pop()==1:launch(url)
                    else:
                        try:start.api('quit',{})
                        except ValueError as e:message(str(e))
                time.sleep(.08)
            gtk.gtk_widget_destroy(w)
        finally:
            server.shutdown()
            thread.join()

if __name__=='__main__':
    if sys.argv[1:2]==['open']:
        launch(Path(sys.argv[2]).as_uri())
    else:
        gtk_init()
        try:
            if sys.argv[1:2]==['pick']:choose()
            else:main()
        except Exception as exc:
            message(str(exc))
            raise
