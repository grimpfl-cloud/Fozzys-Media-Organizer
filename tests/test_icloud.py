import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'App'))
import cleaner
import icloud


class CloudTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.src, self.dest = root/'source', root/'dest'
        for p in (self.src, self.dest, root/'private'):
            p.mkdir()
        self.enterContext(patch.object(cleaner,'HOME',root/'private'))
        self.enterContext(patch.object(cleaner,'archived',return_value=set()))
        self.job = icloud.Assistant()
        self.opts = dict(source=str(self.src), dest=str(self.dest), mib=1, number=0)
        self.photo = self.src/'a.jpg'
        Image.new('RGB',(16,16)).save(self.photo)

    def plan(self):
        self.job.scan(self.opts)
        return self.job.plan['batches'][0]

    def test_duplicates_and_restart(self):
        (self.src/'b.jpg').write_bytes(self.photo.read_bytes())
        batch = self.plan()
        self.assertEqual(self.job.plan['duplicates'],1)
        self.assertIn('date',[row[1] for row in self.job.plan['issues']])
        self.job.export(self.opts,batch)
        self.assertEqual((Path(batch['folder'])/'a.jpg').read_bytes(), self.photo.read_bytes())
        self.job.action('cloudConfirm', dict(id=self.job.plan['id'],number=0,folder=batch['folder'],confirmed=True))
        self.assertEqual(icloud.Assistant().status({})['plan']['confirmed'],1)
        self.assertTrue((self.src/'b.jpg').exists())

    def test_whole_live_group_only(self):
        (self.src/'a.heic.qt').write_bytes(b'x'*1048576)
        (self.src/'b.jpg').write_bytes(self.photo.read_bytes())
        batch = self.plan()
        self.assertEqual(self.job.plan['pairs'],1)
        self.assertEqual(len(batch['files']),2)
        self.assertTrue(batch['review'])
        self.assertEqual(self.job.plan['duplicates'],0)
        self.assertEqual(len(self.job.plan['batches']),2)

    def test_changed_even_with_same_size_and_timestamp(self):
        b = self.plan()
        t = self.photo.stat().st_mtime_ns
        self.photo.write_bytes(b'X'*self.photo.stat().st_size)
        os.utime(self.photo,ns=(t,t))
        with self.assertRaises(ValueError):
            self.job.export(self.opts,b)
        self.assertFalse(list(self.dest.iterdir()))

    def test_stop_keeps_previous_plan(self):
        b = self.plan()
        self.job.stop.set()
        with self.assertRaises(InterruptedError):
            self.job.scan(self.opts)
        with self.assertRaises(InterruptedError):
            self.job.export(self.opts,b)
        self.assertEqual(icloud.Assistant().status({})['plan']['id'],self.job.plan['id'])
        self.assertFalse(list(self.dest.iterdir()))

    def test_reject_overlap(self):
        b = self.plan()
        with self.assertRaises(ValueError):
            self.job.export(dict(self.opts,dest=str(self.src)),b)

    @unittest.skipIf(os.name=='nt','symlink privileges')
    def test_no_links(self):
        (self.src/'linked.jpg').symlink_to(self.photo)
        b = self.plan()
        self.assertEqual(len(b['files']),1)
        self.assertIn('link',[row[1] for row in self.job.plan['issues']])

    def test_preserve_relative_paths(self):
        (self.src/'year').mkdir()
        Image.new('RGB',(16,16),'blue').save(self.src/'year/a.jpg')
        b = self.plan()
        self.job.export(self.opts,b)
        first = Path(b['folder'])
        self.job.export(self.opts,b)
        self.assertNotEqual(first,Path(b['folder']))
        self.assertTrue((first/'year/a.jpg').exists())
        self.assertTrue((first/'a.jpg').exists())

    def test_csv_and_stale_plan(self):
        (self.src/'=sample.jpg').write_bytes(b'unknown')
        self.plan()
        old_id = self.job.plan['id']
        csv = self.job.report(old_id).decode('utf-8-sig')
        self.assertIn("'=sample.jpg", csv)
        self.assertIn('review', csv)
        self.plan()
        with self.assertRaises(ValueError):
            self.job.report(old_id)
