"""Conservative movie admission. An empty result means a standalone video."""
import os,shutil,subprocess
from pathlib import Path
from pymediainfo import MediaInfo

MOVIE_EXT={'mov','mp4','m4v','qt','3gp','3gpp','3g2','mpeg4','m4p','f4v'}
STILLS={'heic','heif','jpg','jpeg','webp','avif','png'}
MARKERS=(b'com.apple.quicktime.still-image-time',b'com.apple.quicktime.live-photo',
         b'com.apple.quicktime.livephoto',b'com.apple.quicktime.live_photo')

def base(name):
    stem,ext=os.path.splitext(name)
    if ext.lower()[1:] in MOVIE_EXT and os.path.splitext(stem)[1][1:].lower() in STILLS:
        stem=os.path.splitext(stem)[0]
    return stem.casefold()

def boxes(p):
    # Read the movie metadata, never search arbitrary compressed samples for tags.
    with p.open('rb') as f:
        length=f.seek(0,os.SEEK_END)
        f.seek(0)
        brand=f.read(12)[4:8]
        if brand not in (b'ftyp',b'moov',b'wide',b'free',b'mdat',b'skip',b'pnot',b'uuid'):
            return 'check' if p.suffix.lower()[1:] in MOVIE_EXT else ''
        offset=0
        for _ in range(4096):
            if offset+8>length:break
            f.seek(offset)
            header=f.read(8)
            size=int.from_bytes(header[:4],'big')
            tag=header[4:]
            if size==1:size=int.from_bytes(f.read(8),'big')
            elif size==0:size=length-offset
            if size<f.tell()-offset or offset+size>length:break
            if tag==b'moov':
                if size>32*1024*1024:return 'check'
                data=f.read(offset+size-f.tell()).lower()
                if any(mark in data for mark in MARKERS):return 'live'
                if b'com.apple.quicktime.content.identifier' in data:return 'possible'
                return '' if b'vide' in data else 'check'
            offset+=size
    return 'check'

def classify(p,paired=False):
    from cleaner import VIDEO
    ext=p.suffix.lower()[1:]
    if ext not in VIDEO:return ''
    try:
        code=boxes(p)
        if code:return code
        if paired or base(p.name)!=p.stem.casefold():return 'possible'
        tracks=MediaInfo.parse(str(p),parse_speed=0.25).video_tracks
        if not any(t.width and t.height and not getattr(t,'cover',None) for t in tracks):return 'check'
        ff=Path(__file__).resolve().parent/'FFmpeg'/'ffmpeg.exe' if os.name=='nt' else shutil.which('ffmpeg')
        if not ff:return 'check'
        # Upper-case V excludes attached album art. Pass-through avoids duplicated frames.
        cmd=[str(ff),'-nostdin','-v','error','-xerror','-protocol_whitelist','file',
             '-threads','2','-i',str(p.absolute()),'-map','0:V:0','-an','-sn','-dn',
             '-vf','scale=8:8','-fps_mode','passthrough','-frames:v','2','-threads','1',
             '-pix_fmt','gray','-f','rawvideo','pipe:1']
        r=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=25,
                         creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        return '' if r.returncode==0 and len(r.stdout)==128 else 'check'
    except Exception:return 'check'
