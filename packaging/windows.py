"""Public Windows starter with the compiled launcher and vendor download script."""
import sys,zipfile
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
import build
folder=root/'dist'/build.NAME
out=root/'public'
out.mkdir(exist_ok=True)
with zipfile.ZipFile(out/(build.NAME+'.zip'),'w',zipfile.ZIP_DEFLATED) as z:
    for pattern in ['App/*.py','App/*.js','App/*.html','App/wheels.json','App/WebView2-*.txt','App/FFmpeg/*.txt','docs/*','*.md','LICENSE','Liesmich.txt']:
        for p in root.glob(pattern):z.write(p,build.NAME+'/'+p.relative_to(root).as_posix())
    z.write(folder/'Fozzys Media Organizer.exe',build.NAME+'/Fozzys Media Organizer.exe')
    z.writestr(build.NAME+'/Einrichten.cmd',(root/'packaging/Einrichten.cmd').read_text().replace('\n','\r\n'))
