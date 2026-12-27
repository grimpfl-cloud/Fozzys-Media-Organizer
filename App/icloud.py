"""One local, resumable import plan. No Apple account or remote writes."""
import csv
import io
import json
import os
import shutil
import tempfile
import threading
import uuid
from collections import defaultdict
from pathlib import Path

from PIL import Image
from pymediainfo import MediaInfo

import cleaner
import dates
import quicktime
import videos

COMMON = set('jpeg jpg heic heif png gif tif tiff mov mp4 m4v'.split())
COMPANIONS = {'aae', 'xmp'}
CAP = 500


def directory(value):
    p = Path(value)
    if not p.is_absolute() or '..' in p.parts or not p.is_dir():
        raise ValueError('Vorhandenen absoluten Ordner wählen / Choose an existing absolute folder')
    cleaner.cleanpath(p)
    return p.resolve(strict=True)


def separate(a, b):
    if a.is_relative_to(b) or b.is_relative_to(a) or a.samefile(b):
        raise ValueError('Getrennte Ordner wählen / Choose separate folders')


def inspect_media(p, ext):
    if ext in COMPANIONS:
        return '', 'sidecar'
    if ext not in COMMON:
        return '', 'format'
    try:
        if ext in cleaner.PHOTO:
            with Image.open(p) as im:
                im.verify()
            _, label = dates.photo(p)
        else:
            tracks = MediaInfo.parse(str(p), parse_speed=0.25).video_tracks
            if not any(t.width and t.height for t in tracks):
                return '', 'format'
            _, label = dates.video(p, False, MediaInfo)
        if label.startswith(('Dateiname', 'Datei ', 'EXIF-Dateidatum', 'Kein ')):
            return label, 'date'
        return label, ''
    except Exception:
        return '', 'format'


def groups(root, excluded, issues, stop):
    def fail(e):
        raise e
    for parent, dirs, names in os.walk(root, onerror=fail):
        if stop.is_set():
            raise InterruptedError()
        base = Path(parent)
        dirs[:] = sorted(n for n in dirs if n.casefold() not in videos.SKIP
                         and not cleaner.blocked(base/n))
        items = defaultdict(list)
        for name in sorted(names):
            p = base/name
            ext = p.suffix[1:].lower()
            if name.startswith('._') or p in excluded:
                continue
            if ext not in cleaner.PHOTO | videos.EXT | COMPANIONS:
                if ext not in {'db','ini'} and not name.startswith('.'):
                    issues.append([str(p.relative_to(root)), 'other'])
                continue
            if cleaner.blocked(p):
                issues.append([str(p.relative_to(root)), 'link'])
                continue
            key = quicktime.base(p.stem if ext in COMPANIONS else name)
            if ext in COMPANIONS and Path(p.stem).suffix[1:].lower() in cleaner.PHOTO:
                key = Path(p.stem).stem.casefold()
            items[key].append((p, ext))
        yield from items.values()


def atomic_save(path, plan):
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    with tempfile.NamedTemporaryFile('w', dir=path.parent, delete=False, encoding='utf8') as f:
        tmp = Path(f.name)
        try:
            json.dump(plan, f, separators=(',', ':'))
            f.flush()
            os.fsync(f.fileno())
        except BaseException:
            f.close()
            tmp.unlink(missing_ok=True)
            raise
    try:
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


class Assistant:
    def __init__(self):
        self.plan = None
        self.stop = threading.Event()
        self.state = dict(busy=False, phase='idle', count=0, current='', error='')
        self.guard = threading.RLock()

    @property
    def path(self):
        return cleaner.HOME/'icloud-plan-v1.json'

    def load(self):
        if self.plan is None and self.path.exists():
            self.plan = json.loads(self.path.read_text('utf8'))

    def scan(self, data):
        root = directory(data['source'])
        separate(root, directory(cleaner.HOME))
        limit = int(data['mib'])
        if not 1 <= limit <= 102400:
            raise ValueError('1–102400 MiB')
        issues, batches, seen, lanes = [], [], {}, {}
        plan = dict(source=str(root), id=uuid.uuid4().hex, mib=limit, batches=batches,
                    issues=issues, duplicates=0, pairs=0)
        for group in groups(root, cleaner.archived(), issues, self.stop):
            files, flags = [], set()
            pair = any(e in quicktime.STILLS for _,e in group) and any(
                e in quicktime.MOVIE_EXT for _,e in group)
            for p, ext in group:
                if self.stop.is_set():
                    raise InterruptedError()
                rel = str(p.relative_to(root))
                self.state['current'] = rel
                before = videos.identity(p)
                date, flag = inspect_media(p, ext)
                if flag:
                    flags.add(flag)
                if ext in quicktime.MOVIE_EXT and not pair:
                    box = quicktime.boxes(p)
                    if box in ('live','possible'):
                        flags.add('orphan')
                    elif box == 'check':
                        flags.add('format')
                digest = cleaner.digest(p, self.stop)
                videos.validate(p, before)
                files.append([rel, before[0], before[1], digest, date])
                self.state['count'] += 1
            if pair:
                flags.add('pair')
            total = sum(f[1] for f in files)
            if total > limit*1048576:
                flags.add('large')
            if not all(f[1] for f in files):
                flags.add('empty')
            key = tuple(sorted((f[1], f[3]) for f in files))
            if key in seen:
                issues.append([files[0][0], 'duplicate', seen[key]])
                plan['duplicates'] += len(files)
                continue
            seen[key] = files[0][0]
            if pair:
                plan['pairs'] += 1
            review = bool(flags - {'date','pair'})
            batch = lanes.get(review)
            if not batch or batch['size'] + total > limit*1048576 or len(batch['files'])+len(files)>CAP:
                batch = dict(review=review, size=0, files=[], folder='', confirmed=False)
                lanes[review] = batch
                batches.append(batch)
            batch['files'].extend(files)
            batch['size'] += total
            for flag in sorted(flags):
                issues.append([files[0][0], flag])
        if self.stop.is_set():
            raise InterruptedError()
        with self.guard:
            atomic_save(self.path, plan)
            self.plan = plan

    def export(self, data, batch):
        root = directory(self.plan['source'])
        dest = directory(data['dest'])
        separate(root, dest)
        if shutil.disk_usage(dest).free < batch['size']:
            raise ValueError('Speicherplatz fehlt / Insufficient free space')
        label = 'Review' if batch['review'] else 'Import'
        prefix = f"Fozzy-{label}-{int(data['number'])+1:04d}-"
        tmp = Path(tempfile.mkdtemp(prefix='.partial-', dir=dest))
        final = dest/(prefix+tmp.name[-8:])
        try:
            for rel, size, mtime, digest, date in batch['files']:
                if self.stop.is_set():
                    raise InterruptedError()
                self.state['current'] = rel
                if Path(rel).anchor or '..' in Path(rel).parts:
                    raise ValueError('Pfad / Path')
                src, dst = root/rel, tmp/rel
                identity = videos.identity(src)
                if identity[:2] != (size, mtime):
                    raise ValueError('Quelle verändert / Source changed: '+rel)
                dst.parent.mkdir(parents=True, exist_ok=True)
                cleaner.cleanpath(dst.parent)
                with src.open('rb') as inp, dst.open('xb') as out:
                    while chunk := inp.read(1024*1024):
                        if self.stop.is_set():
                            raise InterruptedError()
                        out.write(chunk)
                videos.validate(src, identity)
                if cleaner.digest(dst, self.stop) != digest:
                    raise ValueError('SHA-256: '+rel)
                os.utime(dst, ns=(mtime,mtime))
                self.state['count'] += 1
            if self.stop.is_set():
                raise InterruptedError()
            if os.path.lexists(final):
                raise FileExistsError(str(final))
            tmp.rename(final)
            self.change(batch, folder=str(final), confirmed=False)
        finally:
            if tmp.exists():
                shutil.rmtree(tmp, ignore_errors=True)

    def change(self, batch, **values):
        with self.guard:
            previous = batch.copy()
            batch.update(values)
            try:
                atomic_save(self.path, self.plan)
            except Exception:
                batch.update(previous)
                raise

    def report(self, plan_id):
        with self.guard:
            self.load()
            if not self.plan or self.plan['id'] != plan_id:
                raise ValueError('Ansicht aktualisieren / Refresh')
            out = io.StringIO(newline='')
            writer = csv.writer(out, delimiter=';')
            def safe(v):
                return "'"+v if v.lstrip().startswith(('=', '+', '-', '@')) else v
            writer.writerow(['Batch','State','Type','Source','Bytes','SHA256','Date','Notes','Duplicate of'])
            notes = defaultdict(list)
            copies = {}
            for rel, kind, *original in self.plan['issues']:
                notes[rel].append(kind)
                if original:
                    copies[rel] = original[0]
            for i, batch in enumerate(self.plan['batches'],1):
                state = 'confirmed' if batch['confirmed'] else 'copied' if batch['folder'] else 'planned'
                for rel,n,mtime,h,label in batch['files']:
                    writer.writerow([i,state,'review' if batch['review'] else 'import',
                                     safe(rel),n,h,label,','.join(notes.pop(rel,[])), ''])
            for rel, flags in notes.items():
                writer.writerow(['','skipped','',safe(rel),'','','',','.join(flags),safe(copies.get(rel,''))])
            return out.getvalue().encode('utf-8-sig')

    def status(self, d):
        with self.guard:
            self.load()
            info = dict(self.state)
            if self.plan:
                plan = self.plan
                batches = plan['batches']
                info['plan'] = {k:v for k,v in plan.items() if k not in ('issues','batches')}
                info['plan'].update(size=sum(b['size'] for b in batches),
                    total=sum(len(b['files']) for b in batches),
                    confirmed=sum(b['confirmed'] for b in batches),
                    batches=len(batches), issues=len(plan['issues']))
                if not info['busy']:
                    info['marks'] = [('✓ ' if b['confirmed'] else '• ' if b['folder'] else '') +
                                     ('!' if b['review'] else '') for b in batches]
                    index = max(0, int(d.get('number',0)))
                    if index < len(batches):
                        b = batches[index]
                        info['batch'] = dict(size=b['size'], count=len(b['files']), folder=b['folder'],
                                             confirmed=b['confirmed'], review=b['review'])
                    view = d.get('view','files')
                    rows = plan['issues'] if view=='issues' else (
                        batches[index]['files'] if index<len(batches) else [])
                    start = max(0,int(d.get('offset',0)))
                    info.update(rows=rows[start:start+30], length=len(rows))
            return info

    def action(self, action, d):
        with self.guard:
            self.load()
            if self.state['busy']:
                raise ValueError('iCloud busy')
            if (self.plan or {}).get('id') != d.get('id'):
                raise ValueError('Ansicht aktualisieren / Refresh')
            batch = None
            if action != 'cloudScan':
                index = int(d['number'])
                if not self.plan or not 0 <= index < len(self.plan['batches']):
                    raise ValueError('Paket / Batch')
                batch = self.plan['batches'][index]
                if d.get('folder') != batch['folder']:
                    raise ValueError('Ansicht aktualisieren / Refresh')
                if action == 'cloudConfirm' and batch['folder']:
                    self.change(batch, confirmed=d['confirmed'] is True)
                    return True
                if action != 'cloudExport' or batch['confirmed']:
                    raise ValueError('Paket / Batch')
            self.stop.clear()
            self.state = dict(busy=True, phase=action, current='', count=0, error='')
            def run():
                try:
                    if batch is None:
                        self.scan(d)
                    else:
                        self.export(d,batch)
                    self.state['phase'] = 'done'
                except InterruptedError:
                    self.state['phase'] = 'stopped'
                except Exception as exc:
                    self.state.update(phase='error', error=str(exc) or type(exc).__name__)
                finally:
                    self.state['busy'] = False
            threading.Thread(target=run, daemon=False).start()
            return True
