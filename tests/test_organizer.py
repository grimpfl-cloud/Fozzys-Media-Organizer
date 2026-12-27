"""These tests may only operate inside a temporary directory."""
import unittest,sys,tempfile,shutil,hashlib,io,json,os,errno,gc
from pathlib import Path
from unittest.mock import patch
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'App'))
import cleaner,videos,updates,safety,quicktime,start

class TestOrganizer(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.addCleanup(gc.collect)
        base=Path(temp.name)
        for mod,attr in [(cleaner,'HOME'),(videos,'HOME'),(updates,'DATA'),(updates,'APP')]:
            patcher=patch.object(mod,attr,base/'data')
            patcher.start()
            self.addCleanup(patcher.stop)
        self.a=base/'A'
        self.b=base/'B'
        self.a.mkdir();self.b.mkdir()
        self.p=self.a/'Foto_20190103.jpg'
        Image.new('RGB',(16,16),'teal').save(self.p)
        self.orig=self.p.read_bytes()
        self.to=self.b/'archive.jpg'
        self.to.write_bytes(self.orig)
    def plan(self,mode='normal'):
        j=videos.Job()
        j.plan(self.a,self.b,False,True,'photo',True,policy=mode)
        self.assertEqual('Vorschau',j.s['state'])
        return j
    def test_move_kind(self):
        clip=self.a/'film.mp4'
        clip.write_bytes(b'clip')
        with patch.object(quicktime,'classify',return_value=''):
            for quick in [False,True]:
                for kind,expected in [('photo',{self.p.name}),('video',{clip.name}),('both',{self.p.name,clip.name})]:
                    with self.subTest(quick=quick,kind=kind):
                        j=videos.Job()
                        j.plan(self.a,self.b,True,True,kind,False,allphotos=quick,filedate=True)
                        self.assertEqual({Path(row['src']).name for row in j.rows},expected)
    def test_wrong_kind(self):
        with patch.object(start,'job',self.plan()):
            for action in ('videoPreview','videoMove'):
                with self.assertRaisesRegex(ValueError,'Medienart'):
                    start.api(action,dict(id=start.job.s['id'],kind='video',revision=0))
            with self.assertRaisesRegex(ValueError,'Medienart'):
                start.api('videoPlan',{'kind':'xxx'})
            self.assertTrue(self.p.exists())
    def test_quick_photo_only(self):
        clip=self.a/'film.mov'
        clip.write_bytes(b'clip')
        j=videos.Job()
        j.plan(self.a,self.b,True,True,'photo',False,allphotos=True,filedate=True)
        j.begin(0)
        j.move()
        self.assertTrue(clip.exists())
        self.assertFalse(self.p.exists())
        self.assertEqual(next(self.b.rglob(self.p.name)).read_bytes(),self.orig)
    def test_confirmed(self):
        j=self.plan()
        self.assertEqual(j.rows[0]['match'],str(self.to))
        j.preview_action(0,'remove',0)
        self.assertFalse(self.p.exists())
        self.assertEqual(self.to.read_bytes(),self.orig)
        with self.assertRaises(ValueError):j.preview_action(0,'remove',0)
    def test_revision(self):
        j=self.plan()
        with self.assertRaises(ValueError):j.preview_action(0,'remove',6)
        self.assertTrue(self.p.exists())
    def test_missing(self):
        j=self.plan();self.to.unlink()
        with self.assertRaises((OSError,ValueError)):j.preview_action(0,'remove',0)
        self.assertTrue(self.p.exists())
    def test_same_size_same_time(self):
        j=self.plan();s=self.to.stat()
        self.to.write_bytes(self.orig[:-1]+b'0')
        os.utime(self.to,ns=(s.st_atime_ns,s.st_mtime_ns))
        with self.assertRaises(ValueError):j.preview_action(0,'remove',0)
        self.assertTrue(self.p.exists())
    def test_changed_source(self):
        j=self.plan();self.p.write_bytes(b'changed')
        with self.assertRaises(ValueError):j.preview_action(0,'remove',0)
        self.assertEqual(self.p.read_bytes(),b'changed')
    def test_hardlink(self):
        self.to.unlink()
        try:os.link(self.p,self.to)
        except OSError:self.skipTest('No hard links')
        j=self.plan()
        with self.assertRaises(ValueError):j.preview_action(0,'remove',0)
        self.assertTrue(self.p.exists())
    def test_live_pair_after_preview(self):
        j=self.plan()
        self.p.with_suffix('.MOV').write_bytes(b'clip')
        with self.assertRaises(ValueError):j.preview_action(0,'remove',0)
        self.assertTrue(self.p.exists())
    def test_live_tag_renamed(self):
        payload=b'com.apple.quicktime.still-image-time'
        clip=self.a/'different.mp4'
        clip.write_bytes((len(payload)+8).to_bytes(4,'big')+b'moov'+payload)
        self.assertEqual(quicktime.classify(clip),'live')
        scan=cleaner.Scan();scan.run(self.a)
        self.assertEqual([x['p'] for x in scan.items],[str(self.p)])
    def test_conflict(self):
        self.to.unlink()
        dst=self.b/'2019'/self.p.name
        dst.parent.mkdir();dst.write_bytes(b'taken')
        job=self.plan()
        self.assertFalse(job.rows[0].get('canRemove'))
        with self.assertRaises(ValueError):job.preview_action(0,'remove',0)
        self.assertTrue(self.p.exists())
        self.assertEqual(dst.read_bytes(),b'taken')
    def test_merge_and_prune(self):
        for mode in ('merge','prune'):
            self.p.write_bytes(self.orig)
            job=self.plan(mode)
            job.preview_action(0,'remove',0)
            self.assertEqual((job.s['selected'],job.s['deleteCount']),(0,0))
            self.assertEqual(self.to.read_bytes(),self.orig)
    def test_last_copy(self):
        (self.a/'b.jpg').write_bytes(self.orig)
        scan=cleaner.Scan();scan.run(self.a)
        self.assertEqual(scan.status['exact'],1)
        with self.assertRaises(ValueError):scan.selection([0,1])
        x,keep=scan.selection([0])[0]
        scan.put(x,keep,delete=True)
        self.assertEqual(len(list(self.a.glob('*.jpg'))),1)
    def test_quarantine_collision_and_restore(self):
        (self.a/'b.jpg').write_bytes(self.orig)
        scan=cleaner.Scan();scan.run(self.a)
        x,y=scan.selection([0])[0]
        uid=scan.put(x,y)
        p=Path(x['p']);p.write_bytes(b'new')
        with self.assertRaises(FileExistsError):cleaner.restore(uid)
        self.assertEqual(p.read_bytes(),b'new')
        p.unlink();cleaner.restore(uid)
        self.assertEqual(p.read_bytes(),self.orig)
    def test_wrong_volume_copy(self):
        move=videos.move_no_replace
        def force(a,b):
            if a==self.p:raise OSError(errno.EXDEV,'test')
            return move(a,b)
        with patch.object(videos,'move_no_replace',force),patch.object(videos.shutil,'copyfileobj',lambda a,b,n:b.write(b'bad')):
            with self.assertRaises(OSError):videos.transfer(self.p,self.b/'new.jpg',videos.identity(self.p))
        self.assertEqual(self.p.read_bytes(),self.orig)
        self.assertFalse((self.b/'new.jpg').exists())
    def test_stop(self):
        j=self.plan('prune');j.begin(0);j.stop.set();j.move()
        self.assertTrue(self.p.exists())
    def test_disabled_update(self):
        with patch.object(updates,'fetch') as f:
            self.assertEqual(updates.check(True),{})
            f.assert_not_called()
    def test_windows_certificate_retry(self):
        def expired():
            raise updates.urllib.error.URLError(updates.ssl.SSLCertVerificationError('expired'))
        def curl(args,**kw):
            self.assertEqual(args[1],'-q')
            self.assertNotIn('--insecure',args)
            self.assertNotIn('-L',args)
            Path(args[args.index('--output')+1]).write_bytes(b'test')
            return updates.subprocess.CompletedProcess(args,0,b'200 ')
        with patch.object(updates,'WINDOWS',True), patch.dict(os.environ,SystemRoot='C:/Windows'), patch.object(updates.subprocess,'run',side_effect=curl) as run:
            with updates.verified(expired,'https://github.com/test',5,updates.GH_HOSTS) as f:
                self.assertEqual(f.read(),b'test')
            run.side_effect=None
            run.return_value=updates.subprocess.CompletedProcess([],60,b'')
            with self.assertRaisesRegex(ValueError,'Windows-Zertifikate'):
                with updates.verified(expired,'https://github.com/test',5,updates.GH_HOSTS):pass
            run.return_value=updates.subprocess.CompletedProcess([],0,b'302 https://invalid.example/download')
            with self.assertRaisesRegex(ValueError,'redirect blocked'):
                with updates.windows_fetch('https://github.com/test',5,updates.GH_HOSTS):pass
            self.assertEqual(run.call_count,3)
    def test_no_retry_unrelated(self):
        def offline():raise updates.urllib.error.URLError('offline')
        with patch.object(updates,'WINDOWS',True), patch.object(updates,'windows_fetch') as retry:
            with self.assertRaises(updates.urllib.error.URLError):
                with updates.verified(offline,'https://github.com/test',5,updates.GH_HOSTS):pass
            retry.assert_not_called()
    def test_channel(self):
        for channel in ('stable','beta'):
            updates.save(dict(repo='sample/other',channel=channel,auto=True))
            self.assertEqual(updates.settings()['repo'],updates.REPO)
            name='Fozzys-Media-Organizer-3.2.0-beta.6-'+updates.SUFFIX
            feed=[dict(tag_name='v3.2.0-beta.6',draft=False,prerelease=True,body='notes',
                       assets=[dict(name=name,size=3,digest='sha256:'+'1'*64)])]
            with patch.object(updates,'fetch',return_value=io.BytesIO(json.dumps(feed).encode())) as f:
                result=updates.check(True)
                self.assertEqual(result.get('notes'),'notes' if channel=='beta' else None)
                self.assertEqual(f.call_count,1)
                self.assertFalse((updates.DATA/'Updates').exists())
    def test_auto_cannot_download(self):
        updates.save(dict(auto=True))
        with self.assertRaises(ValueError):updates.check(True,'v3.2.0')
    def test_invalid_repo(self):
        with self.assertRaises(ValueError):updates.repository('owner/repo/../../other')
    def test_update_digest(self):
        updates.save(dict(repo='sample/organizer',auto=True))
        name='Fozzys-Media-Organizer-3.2.0-'+updates.SUFFIX
        for data in [b'bad',b'zip']:
            info=[dict(tag_name='v3.2.0',draft=False,assets=[dict(name=name,size=3,digest='sha256:'+hashlib.sha256(b'zip').hexdigest())])]
            with patch.object(updates,'fetch',side_effect=[io.BytesIO(json.dumps(info).encode()),io.BytesIO(data)]):
                if data==b'bad':
                    with self.assertRaises(ValueError):updates.check(download="v3.2.0")
                    self.assertFalse((updates.DATA/'Updates'/name).exists())
                else:self.assertEqual(Path(updates.check(download="v3.2.0")['path']).read_bytes(),data)
    def test_path_escape(self):
        with self.assertRaises(ValueError):videos.separate(self.a,self.a)
        with self.assertRaises(ValueError):videos.separate(self.a,self.a.parent)
    def test_symlink(self):
        self.to.unlink()
        try:self.to.symlink_to(self.p)
        except OSError:self.skipTest('No symlink permission')
        j=self.plan()
        self.assertFalse(j.rows[0].get('canRemove'))
    def test_purge_tampering(self):
        (self.a/'b.jpg').write_bytes(self.orig)
        scan=cleaner.Scan();scan.run(self.a)
        scan.put(*scan.selection([0])[0])
        plan=cleaner.purge_plan()
        q=Path(plan[0][2]);q.write_bytes(b'new')
        cleaner.purge(scan,plan,'Fertig')
        self.assertEqual(q.read_bytes(),b'new')
    def test_purge_only_journal(self):
        (self.a/'b.jpg').write_bytes(self.orig)
        scan=cleaner.Scan();scan.run(self.a)
        scan.put(*scan.selection([0])[0])
        plan=cleaner.purge_plan()
        q=Path(plan[0][2]);unrelated=q.with_name('other.jpg');unrelated.write_bytes(self.orig)
        cleaner.purge(scan,plan,'Fertig')
        self.assertFalse(q.exists())
        self.assertTrue(unrelated.exists())
        self.assertFalse(cleaner.purge_plan())
    def test_blank_target(self):
        self.to.unlink()
        j=self.plan('merge')
        j.begin(0);j.move()
        self.assertEqual((self.b/'2019'/self.p.name).read_bytes(),self.orig)
        self.assertFalse(self.p.exists())
    def test_merge_skipped_original(self):
        self.to.unlink()
        (self.a/'copy.jpg').write_bytes(self.orig)
        j=self.plan('merge')
        original=next(i for i,row in enumerate(j.rows) if not row.get('delete'))
        j.select('row',False,original)
        j.begin(1);j.move()
        self.assertEqual(len(list(self.a.glob('*.jpg'))),2)
        self.assertEqual(j.s['deleted'],0)
    def test_renamed_live_in_video_plan(self):
        payload=b'com.apple.quicktime.live-photo-info'
        (self.a/'renamed.mov').write_bytes((len(payload)+8).to_bytes(4,'big')+b'moov'+payload)
        job=videos.Job()
        job.plan(self.a,self.b,True,True,'video',False)
        self.assertEqual(job.s['found'],0)
        self.assertTrue((self.a/'renamed.mov').exists())
    def test_file_date_before_filename(self):
        import datetime
        ts=datetime.datetime(2022,6,12,12).timestamp()
        os.utime(self.p,(ts,ts))
        for mode,expected in [(True,'2022'),(False,'2019')]:
            j=videos.Job()
            j.plan(self.a,self.b,False,True,'photo',False,filedate=mode)
            self.assertEqual(j.rows[0]['year'],expected)
