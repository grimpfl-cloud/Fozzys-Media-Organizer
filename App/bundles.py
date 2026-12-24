"""Verbundregeln und gemeinsame Verarbeitung vollständiger HEIC/MOV-Paare."""
from pathlib import Path
from collections import defaultdict
import os,json,uuid,quicktime
from rates import Rates

DEFAULT={'live':True,'side':True,'json':False,'raw':False,'same':False,'off':False}

def settings(value=None):
    from cleaner import db
    with db() as c:
        if value is not None:
            if set(value)!=set(DEFAULT) or any(type(v)!=bool for v in value.values()):
                raise ValueError('Ungültige Schutzoptionen')
            c.execute("INSERT OR REPLACE INTO settings VALUES('bundles',?)",(json.dumps(value),))
            return value.copy()
        row=c.execute("SELECT value FROM settings WHERE name='bundles'").fetchone()
        return {**DEFAULT,**(json.loads(row[0]) if row else {})}

def index(names):
    result=defaultdict(list)
    for name in names:
        stem,ext=os.path.splitext(name)
        result[quicktime.base(name)].append((name,ext.lower()[1:]))
    return result

def inspect(p,rules,idx=None):
    from cleaner import PHOTO,VIDEO,RAW,SIDE
    if idx is None:idx=index(os.listdir(p.parent))
    ext=p.suffix[1:].lower()
    companions=idx.get(quicktime.base(p.name),[])+idx.get(p.name.casefold(),[])
    paired=ext in VIDEO and any(t in quicktime.STILLS for _,t in companions)
    qt=quicktime.classify(p,paired)
    suspect=bool(qt)
    enabled=[];other=[];live=[];relevant=[]
    for name,suffix in companions:
        if name==p.name or suffix not in PHOTO|VIDEO|SIDE:continue
        types={ext,suffix}
        if types & VIDEO and types & quicktime.STILLS:
            suspect=True
            relevant.append(name)
            enabled.append('Mögliches Live Photo · '+name)
            if 'heic' in types and types & {'mov','qt'}:
                code=qt if ext in VIDEO else quicktime.classify(p.with_name(name),True)
                if code=='live' or ('mov' in types and code=='possible'):live.append(name)
            continue
        if suffix in ('aae','xmp'):key,label='side','Bearbeitungsdaten'
        elif suffix=='json':key,label='json','JSON-Metadaten'
        elif types&RAW and types&{'jpg','jpeg'}:key,label='raw','RAW/JPEG'
        else:key,label='same','Gleicher Basisname'
        relevant.append(name)
        text=label+' · '+name
        (enabled if rules[key] and not rules['off'] else other).append(text)
    if qt:enabled.insert(0,{'live':'Apple Live Photo · Bewegungsteil','possible':'Mögliches Live Photo','check':'Videospur nicht sicher lesbar'}[qt])
    return dict(qt=qt,qtRelated=suspect,lock=bool(enabled),reason=' · '.join(enabled+other),live=bool(live) or suspect,
        mate=live[0] if len(live)==1 and len(relevant)==1 else '',
        review=bool(relevant) and not rules['off'])

def groups(scan):
    found=defaultdict(list)
    lookup={x['p']:x for x in scan.items if x.get('live') and not x['gone']}
    for x in lookup.values():
        if x['v'] or not x.get('mate') or not x['h']:continue
        p=Path(x['p'])
        y=lookup.get(str(p.with_name(x['mate'])))
        if not y or y['mate']!=p.name or not y['h'] or not y['v']:continue
        found[x['h'],y['h']].append((x,y))
    return [sorted(g,key=lambda t:t[0]['p'].casefold()) for g in found.values() if len(g)>1]

