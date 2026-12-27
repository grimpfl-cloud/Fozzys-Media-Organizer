import hashlib, sqlite3, sys, tempfile, threading, unittest, zipfile
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'App'))
import start,winupdate as w

class UpdateTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name).resolve()
        (self.root/'App').mkdir()
        (self.root/'Daten').mkdir()
        (self.root/'App/wheels.json').write_bytes(b'{}')
        (self.root/w.EXE).write_bytes(b'MZold')
        (self.root/'Daten/updates.json').write_bytes(b'{"channel":"beta"}')
        (self.root/'App/unrelated.jpg').write_bytes(b'photo')
        self.db=self.root/'Daten/index.db'
        conn=sqlite3.connect(self.db)
        conn.execute('CREATE TABLE journal (entry TEXT)')
        conn.execute("INSERT INTO journal VALUES ('example')")
        conn.commit();conn.close()
        self.file=self.root/'fixture.zip'
        self.files={name:b'' for name in w.REQUIRED}
        self.files.update({w.EXE:b'MZnew','App/wheels.json':b'{}','App/updates.py':b"CURRENT='4.0.0'"})
    def stage(self,expected=None):
        with zipfile.ZipFile(self.file,'w') as z:
            for name,data in self.files.items():z.writestr('Fozzys-Media-Organizer-4.0.0-Windows-x64/'+name,data)
        return w.stage_update(self.root,self.file,expected or hashlib.sha256(self.file.read_bytes()).hexdigest(),'4.0.0','3.2.0')
    def assert_data(self,work):
        self.assertEqual((self.root/'App/unrelated.jpg').read_bytes(),b'photo')
        self.assertEqual((work/'previous/Daten/updates.json').read_bytes(),(self.root/'Daten/updates.json').read_bytes())
        for path in (work/'previous/Daten/index.db',self.db):
            conn=sqlite3.connect(path)
            self.assertEqual(conn.execute('SELECT entry FROM journal').fetchone(),('example',))
            conn.close()
    def test_apply_and_snapshot(self):
        work=self.stage()
        w.apply(self.root,work,self.files,lambda:None)
        self.assertEqual((self.root/w.EXE).read_bytes(),b'MZnew')
        self.assertEqual((work/'previous'/w.EXE).read_bytes(),b'MZold')
        self.assert_data(work)
    def test_failed_launch(self):
        work=self.stage()
        with self.assertRaises(TimeoutError):w.apply(self.root,work,self.files,lambda:(_ for _ in ()).throw(TimeoutError()))
        self.assertEqual((self.root/w.EXE).read_bytes(),b'MZold')
        self.assertFalse((self.root/'App/start.py').exists())
        self.assert_data(work)
    def test_partial_replace_failure(self):
        work=self.stage()
        original=w.replace
        def fail(src,dst):
            if src.name==w.EXE:raise PermissionError()
            original(src,dst)
        with patch.object(w,'replace',fail),self.assertRaises(PermissionError):
            w.apply(self.root,work,['App/start.py',w.EXE],lambda:None)
        self.assertFalse((self.root/'App/start.py').exists())
        self.assert_data(work)
    def test_reject_unsafe_paths(self):
        for name in ('../escape','Daten/index.db','App/../hi','App/COM1.py','App/START.py','App/test.py:stream','App/win/python.exe'):
            self.files[name]=b'bad'
            with self.assertRaises(ValueError,msg=name):self.stage()
            del self.files[name]
    def test_bad_hash(self):
        with self.assertRaises(ValueError):self.stage('0'*64)
    def test_incompatible_runtime(self):
        self.files['App/wheels.json']=b'changed'
        with self.assertRaises(ValueError):self.stage()
    def test_wrong_version(self):
        self.files['App/updates.py']=b"CURRENT='1.0.0'"
        with self.assertRaises(ValueError):self.stage()
    def test_running_scan(self):
        with patch.object(start,'install_update') as install,patch.dict(start.scan.status,phase='Suche'):
            with self.assertRaises(ValueError):start.api('updateInstall',{'confirmed':True})
            install.assert_not_called()
    def test_running_job(self):
        with patch.object(start,'install_update') as install,patch.object(start.job,'running',return_value=True):
            with self.assertRaises(ValueError):start.api('updateInstall',{'confirmed':True})
            install.assert_not_called()
    def test_manual_only(self):
        with patch.object(start,'install_update') as install:
            for args in [{},{'automatic':True,'confirmed':True}]:
                with self.assertRaises(ValueError):start.api('updateInstall',args)
            install.assert_not_called()
    def test_handshake(self):
        with patch.object(start,'ready_check',lambda:None):
            with self.assertRaises(ValueError):start.api('scan',{})
            self.assertTrue(start.api('updateReady',{}))
            self.assertIsNone(start.ready_check)
