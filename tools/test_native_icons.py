#!/usr/bin/env python3
"""DTP 12.4.1. Check native aliases, resource states, click-through and editor art.
Run from an extracted package with python3 -B tools/test_native_icons.py [base_mod].
Stellaris and DLC files are resolved by the game and are not required here.
"""
from pathlib import Path
import sys,re,collections
from native_icons import rd,RESOURCE,repeat_ids,COLLISION,LEADER,BONUS_EDITOR,BONUS_MAIN,GRANTS
M=Path(sys.argv[1]) if len(sys.argv)>1 else (Path(__file__).resolve().parents[1]/'dtp_toolpack')
I=M/'interface'
gfx=rd(I/'dtp_gameicons.gfx')
pairs=re.findall(r'(?i)name = "(GFX_dtp_\w+)"\s*textureFile = "([^"]+)"',gfx)
refs=dict(pairs)
assert len(pairs)==len(refs)==2989
assert refs[COLLISION]=='gfx/interface/dtp/res/food.dds'
assert refs[LEADER]=='gfx/interface/icons/traits/leader_trait_icons/food.dds'
for alias,p in pairs:
    if '/dtp/res/' in p:
        assert (M/p).read_bytes()==(Path(__file__).resolve().parent/'vanilla_gfx/resources'/Path(p).name).read_bytes(),p
def elements(s):
    for line in s.splitlines():
        if 'effectbuttonType={' not in line:continue
        d=dict(re.findall('([a-zA-Z]+)="([^"]+)"',line))
        d['x'],d['y'],d['w'],d['h']=map(int,re.findall(r'[xy]=(-?\d+)',line)[:4])
        d['file']=refs.get(d['quadTextureSprite'],'')
        d['pass']='alwaysTransparent=yes' in line
        yield d
def geometry(s):
    for d in elements(s):
        w,h=d['w'],d['h']
        if d['file'].startswith('gfx/event_pictures/'):
            assert abs(w-3*h)<=2,d
        elif d['file'] or d['quadTextureSprite'].startswith(('GFX_planet_type_','GFX_ship_size_','GFX_colony_type_')):
            assert w==h and w>0,d
def selection(s):
    elements1=list(elements(s));by={d['name']:d for d in elements1}
    native=[d for d in elements1 if d['name'].startswith('dtp_v41_')]
    assert len(native)==107
    for d in native:
        base=by[d['name'][8:]]
        assert d['pass'] and 'buttonText' not in d and 'shortcut' not in d and d['effect']==base['effect']
        assert d.get('tooltipText')==base.get('tooltipText')
        assert d['file'] or d['quadTextureSprite'].startswith(('GFX_planet_type_','GFX_ship_size_'))
        for a,b in [('x','w'),('y','h')]:
            assert base[a]<=d[a] and d[a]+d[b]<=base[a]+base[b]
        assert s.index('name="'+base['name']+'"')<s.index('name="'+d['name']+'"')
    assert by['dtp_v41_dtp_o_relics']['file']=='gfx/interface/dtp/res/minor_artifacts.dds'
    assert by['dtp_o_tech']['y']+by['dtp_o_tech']['h']<by['dtp_o_relics']['y']
    assert by['dtp_o_relics']['y']+by['dtp_o_relics']['h']<by['dqfgfr6d']['y']
    for k,target in BONUS_MAIN.items():assert Path(by['dtp_v41_'+k]['file']).stem==target
    quick='dqt7oyqe dqkhs1aw dqo7c4i0 dqajw2nc dqkn2xll dqazrde6'.split()
    assert [Path(by['dtp_v41_'+k]['file']).stem for k in quick]==['energy','minerals','alloys','influence','unity','consumer_goods']
    # Pair all 19 selector states with the two versions of each button.
    selector_keys='dq2wy3ep dq4xoqd7 dqah2lkv dqg9wr2e dq03btk3 dq44p0gd dqb4pbe0 dqlyrnx4 dqc7qoj6 dq232o89 dqh21r2k dqc5l0gy dq5vpccn dq1zgl1a dqdf0657 dq9oyc51 dq1hx9of dq6jr166 dqqt1v7c'.split()
    cells=[d for d in elements1 if d.get('buttonText') in selector_keys and d['w']==144 and d['x'] in (-668,-518,-368,-218) and d['quadTextureSprite'] in ('GFX_dtp_btn','GFX_dtp_btn_on') and d['y'] in ({268,304,340,376,412} if by['dqsy9yxc']['h']==720 else {56+round((y-56)*.86) for y in (268,304,340,376,412)})]
    assert len(cells)==38
    for selected in (False,True):
        group=sorted((d for d in cells if d['quadTextureSprite'].endswith('_on')==selected),key=lambda d:(d['y'],d['x']))
        assert len(group)==len(RESOURCE) and [d['buttonText'] for d in group]==selector_keys
        for key,d in zip(RESOURCE,group):
            if key=='nanites':
                assert d['buttonText']=='dq1hx9of'
                continue
            key={'sr_dark_matter':'dark_matter_large','sr_living_metal':'sr_living_metal_large'}.get(key,key)
            icon=[z for z in elements1 if z['effect']==d['effect'] and z['file']]
            assert len(icon)==1 and icon[0]['file']=='gfx/interface/dtp/res/'+key+'.dds',(key,d,icon)
    assert not re.search(r'GFX_dtp_ib_\w+_(?:energy|minerals|alloys|influence|goods|food|unity|nanites)"',s)
    return native
data=rd(I/'dtp_planet_editor.gui')
geometry(data);native=selection(data)
patch=M.parent/'dtp_toolpack_uiod/interface/dtp_planet_editor.gui'
if patch.exists():
    pg=rd(patch)
    geometry(pg);assert native==selection(pg)
print('OK — 107 passive overlays, click and tooltip bindings, six shortcuts, all 38 selector states')
repeat=repeat_ids(M,data.splitlines())
for lang in (M/'localisation').iterdir():
    labels={k:v for p in lang.glob('*.yml') for k,v in re.findall(r'(?m)^ (\w+):0 "(.*)"$',rd(p))}
    assert labels['dtp_o_relics_tt'] and 'dtp_o_relics' in labels
    for key,grant in GRANTS.items():assert '£'+grant[0]+'£' in labels[key] and '[' not in labels[key] and len(labels[key])>18
    for key in ('dqfn3wxs','dqya60yi'):
        assert re.findall('£(\\w+)£',labels[key])==['energy','minerals','alloys','influence','unity']
    for key,res in repeat.items():
        assert re.findall('£(\\w+)£',labels[key])==[res],(key,lang)
    assert '£nanites£' in labels['dq1hx9of'] and '12.10.1' in labels['dqoi186k']
print('OK — 102 repeat actions, 19 resources, ten localisation folders')
for text,code,n in [(rd(I/'dtp_editor_windows.gui'),'ed',17),(rd(I/'dtp_planet_windows.gui'),'pe',14)]:
    geometry(text)
    if code=='ed':
        found={z['name']:Path(z['file']).stem for z in elements(text) if z['name'] in BONUS_EDITOR}
        assert found==BONUS_EDITOR
    windows=re.split(r'name = "dtp_'+code+r'_win_(\d+)"',text)
    assert len(windows)==1+2*n
    for num,window in zip(windows[1::2],windows[2::2]):
        key='dtp_'+code+'opt_'+num
        icons=[]
        for suffix in ('','_on'):
            template=windows[0].split('name = "'+key+suffix+'"')[1].split('containerWindowType = {')[0]
            icons.append(re.search(r'name = "dtp_tab_icon".*?quadTextureSprite = "([^"]+)"',template)[1])
        a=list(elements(window))
        head=[z for z in a if z['quadTextureSprite']=='GFX_dtp_'+code[0]+'banner_'+num]
        assert len(head)==1
        face=[z for z in a if z['file'] and z['effect']==head[0]['effect'] and 230<=z['x']<247]
        assert len(face)==1 and face[0]['quadTextureSprite']==icons[0]==icons[1]
        if code=='ed' and num=='17':
            art=[z for z in a if '/relics/' in z['file'] or '/specimens/' in z['file']]
            assert len(art)==329 and len({z['file'] for z in art if '/relics/' in z['file']})==68
            btn=[z for z in a if z['quadTextureSprite'] in ('GFX_dtp_ec','GFX_dtp_ecl')]
            assert collections.Counter(z['effect']for z in btn)==collections.Counter(z['effect']for z in art)
        if code=='ed' and num=='11':assert sum(z['quadTextureSprite']==LEADER for z in a)==3
print('OK — 31 native editor headers, 68 relics, 261 specimens and three farming traits')

