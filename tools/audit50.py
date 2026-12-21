#!/usr/bin/env python3
"""DTP. Offline structural audit. python3 -B tools/audit50.py [mod] [--json]
Counts generated data, never RAM, game speed, crash freedom, or native syntax validity.
"""
import re,sys,ast,collections,struct,json
from pathlib import Path
from optimize import parse
def rd(f):return f.read_text(encoding="utf-8-sig")
def verify(m):
    patch=m.parent/'dtp_toolpack_uiod'
    stats={};warnings={}
    def check(s,fn):
        t=re.sub(r'"(?:\\.|[^"\\])*"|#[^\n]*','',s)
        d=0
        for c in re.findall('[{}]',t):
            d+=1 if c=='{' else -1
            assert d>=0,fn
        assert d==0,(fn,d)
    scripts={p:rd(p)for path in ('common','events')for p in (m/path).rglob('*.txt')}
    stats['scripts']=len(scripts);stats['script_bytes']=sum(p.stat().st_size for p in scripts)
    bdefs=set();named=collections.defaultdict(list);refs=[];nops=collections.Counter()
    for f,s in scripts.items():
        check(s,f)
        for k,op,body in parse(s):
            if k is None:continue
            if f.parent.name in ('scripted_triggers','scripted_effects','button_effects'):
                named[f.parent.name,k].append(f.name)
                if f.parent.name=='button_effects':bdefs.add(k)
            if f.parent.name=='events' and k.endswith('event'):
                d={key:val for key,o,val in body}
                if 'id'in d:named['events',d['id']].append(f.name)
        refs.extend(re.findall(r'\b(?:country_event|planet_event|fleet_event|ship_event|event|system_event)\s*=\s*\{\s*id\s*=\s*(dtp\w*\.\d+)',s))
        nops.update(re.findall(r'\b(every_country|every_system|every_owned_fleet)\s*=\s*\{',s))
    duplicate={str(k):v for k,v in named.items()if len(v)>1}
    assert not duplicate,list(duplicate.items())[:6]
    for folder in ('scripted_triggers','scripted_effects','button_effects','events'):
        stats[folder]=sum(1 for k,v in named if k==folder)
    events={v for k,v in named if k=='events'}
    assert not set(refs)-events,set(refs)-events
    stats['calls']=len(refs)
    # Static counter for the entire monthly event, including conditional subloops.
    s=scripts[m/'events/dtp_catalog_events.txt']
    monthly=s[s.index('id = dtp.1207'):].split('\n}',1)[0]
    for k in ('every_country','every_owned_fleet'):
        stats['monthly_'+k]=len(re.findall(r'\b'+k+r'\s*=\s*\{',monthly))
    # Dedicated UI entity checks in base and UIOD.
    files={p.name:rd(p) for p in (m/'interface').glob('*.gui')}
    gfx='\n'.join(rd(f)for f in (m/'interface').glob('*.gfx'))
    for f in (m/'interface').glob('*.gfx'):check(rd(f),f)
    banks={}
    for folder in (m/'localisation').iterdir():
        keys={}
        for f in folder.glob('*.yml'):
            assert f.read_bytes().startswith(b'\xef\xbb\xbf')
            assert rd(f).splitlines()[0]=='l_'+folder.name+':'
            for k,v in re.findall(r'(?m)^ (\S+?):0 "(.*)"$',rd(f)):
                assert k not in keys,(folder,k)
                keys[k]=v
        banks[folder.name]=keys
    keys=banks['english']
    assert all(v.keys()==keys.keys() for v in banks.values())
    stats.update(language_folders=len(banks),loc_keys=len(keys))
    for language,d in banks.items():
        for k,v in d.items():
            assert sorted(re.findall(r'\[[^\]]+\]',v))==sorted(re.findall(r'\[[^\]]+\]',keys[k])),(language,k)
            for x in re.findall(r'\$((?:dtp_|dq)\w+)\$',v):assert x in keys,(language,k,x)
    groups=collections.Counter()
    for kind in ['base','uiod']:
        if kind=='uiod':
            if not (patch/'interface').is_dir():continue
            files.update({p.name:rd(p)for p in (patch/'interface').glob('*.gui')})
        gui='\n'.join(files.values())
        for n,t in files.items():check(t,n)
        effects=re.findall(r'\beffect\s*=\s*"((?:dtp_|dq)\w+)"',gui)
        assert not set(effects)-bdefs,(kind,list(set(effects)-bdefs)[:8])
        lookup=re.findall(r'\b(?:tooltipText|buttonText|text)\s*=\s*"((?:dtp_|dq)\w+)"',gui)
        assert not set(lookup)-keys.keys(),(kind,list(set(lookup)-keys.keys())[:8])
        stats[kind+'_layers']=len(effects)
        stats[kind+'_lookup']=len(lookup)
        stats[kind+'_unreferenced_buttons']=len(bdefs-set(effects))
        for x,t in files.items():
            if kind=='base':
                for num,panel in re.findall(r'(?ms)name = "dtp_((?:pe|ed)_win_\d+)"(.*?)(?=name = "dtp_(?:pe|ed)_win_|\Z)',t):
                    groups[num]=panel.count('effectbuttonType={')
        assert len(groups)==31
        assert gui.count('name = "dtp_grab"')==31
        active=[l for l in gui.splitlines() if 'effectbuttonType={' in l and 'clicksound='in l and 'alwaysTransparent=yes' not in l]
        assert all('tooltipText='in l for l in active)
        stats[kind+'_clicksounds']=len(active)
    stats['editors']=dict(groups)
    assets=list((m/'gfx').rglob('*.dds'))
    stats.update(dds=len(assets),dds_bytes=sum(p.stat().st_size for p in assets))
    formats=collections.Counter()
    for d in assets:
        raw=d.read_bytes()
        assert raw[:4]==b'DDS 'and len(raw)>=128 and all(struct.unpack_from('<II',raw,12)),d
        formats[raw[84:88].decode('ascii','replace').strip('\x00')or str(struct.unpack_from('<I',raw,88)[0])+'bit']+=1
    stats['formats']=dict(formats)
    links=set(x.replace('\\','/').lower() for x in re.findall(r'(?i)texturefile\s*=\s*"([^"]+)"',gfx))
    stats['dds_not_in_gfx']=sorted(d.relative_to(m).as_posix() for d in assets if d.relative_to(m).as_posix().lower() not in links)
    stats['tools_python']=len(list((m/'tools').rglob('*.py')))
    for p in (m/'tools').rglob('*.py'):ast.parse(rd(p))
    for p in (m/'tools').rglob('*.json'):json.loads(rd(p))
    return stats
if __name__=='__main__':
    args=[x for x in sys.argv[1:]if not x.startswith('--')]
    m=Path(args[0]) if args else (Path(__file__).resolve().parents[1]/'dtp_toolpack')
    result=verify(m)
    print(json.dumps(result,ensure_ascii=False,indent=2))

