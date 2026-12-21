#!/usr/bin/env python3
"""DTP 12.4.1. Bind content to the native Stellaris art already used in DTP.
Input: 12.4.0 with the matching 12.4.1 orbit_skin.cjs pass. Run once per clean build:
    python3 native_icons.py PATH_TO_BASE [PATH_TO_UIOD]
No game artwork is generated here. Runtime graphics use existing DDS or game references.
"""
from pathlib import Path
import sys,re,collections
RESOURCE=('energy','minerals','food','alloys','consumer_goods','influence','unity',
    'physics_research','society_research','engineering_research','exotic_gases',
    'rare_crystals','volatile_motes','sr_dark_matter','sr_living_metal','sr_zro',
    'nanites','minor_artifacts','astral_threads')
LEADER='GFX_dtp_native_farm_trait'
COLLISION='GFX_dtp_gv1xs95'
PLANET='GFX_planet_type_continental'
FLEET='GFX_ship_size_military_8'
NATIVE={'energy':'energy','minerals':'minerals','food':'food','alloys':'alloys',
        'goods':'consumer_goods','influence':'influence','unity':'unity',
        'clock':'time','book':'unity','leader':'icon_council','chip':'physics_research',
        'flask':'physics_research','planet':PLANET,'fleet':FLEET,'colony':'GFX_ship_size_colonizer',
        'dna':'species_right_citizenship'}
SCENES={'dq73j6j7':'friendly_amoeba','dqup5cnm':'space_crystals','dqin4fel':'tiyanki_family','dqvznduu':'storm_formation'}
SPECIAL={**SCENES,'dtp_o_relics':'minor_artifacts','dqg4vnef':'slot_available','dtp_o_empire':'auth_imperial',
    'dtp_o_tech':'physics_research','dtp_o_leader':'icon_council',
    'dqe0g7cv':'resolution_create_council','dqej8rap':'leviathans_small',
    'dqvprn5c':'diplomatic_weight','dqu8xdmy':'physics_research',
    'dqtixjkj':'energy','dqvj10bt':FLEET,'dq0cxe92':FLEET}
SECTION={'3':'energy','5':PLANET,'6':FLEET}
STYLES={'n':'btn','go':'btn_go','win':'btn_win','on':'btn_on','warn':'btn_warn','dng':'btn_danger'}
def rd(p):return p.read_text(encoding="utf-8")
def save(p,s):p.write_text(s,encoding="utf-8",newline="\n")
def defs(p,pattern):
    return {k:' '.join(v.split())for f in p.glob(pattern)for k,v in re.findall(r'(?ms)^(\w+) = (\{.*?^\})',rd(f))}
# Reuse the game's existing technology and modifier artwork for custom DTP bonuses.
# The same symbol represents the active and inactive states, including in the editor.
BONUSES=[
 ('tech_repeatable_weapon_type_kinetic_fire_rate','dqvkniea dqr5jwm4','dq4wpow0 dq3kgcg4'),
 ('tech_cruiser_hull_1','dqwlfpdi dqfzq45c','dqfdbm1o dq2c04wg'),
 ('tech_repeatable_improved_shield_output','dq3dkesq dqys4pf6','dqm7wkwg dq2y4p01'),
 ('tech_repeatable_improved_armor_output','dq3j4hne dqgjltpz','dqr09tcs dqq4hxho'),
 ('tech_thrusters_3','dqvyd12i dq2qqqwt','dqghqlzj dqa6qxj0'),
 ('tech_weaver_bio_evasion_1','dqvjyvfy dqheikg2',''),
 ('tech_kinetic_artillery_2','dqmk9zew dq6dqsjm','dqmhiy19 dqzt4qou'),
 ('mod_navy_size_add','','dqe3b01o dqf0af8m'),
 ('tech_repeatable_improved_army_damage','','dqnyowiw dqokqso6'),
 ('tech_repeatable_improved_starbase_capacity','','dqxk9bxz dqb6u7da'),
 ('tech_mega_shipyard','','dqooti89 dql1zbjf'),
 ('building_resource_silo','','dqygv219 dq4uqeel'),
 ('tech_cultural_envoys','','dq4ezdyz dqhbghh4'),
 ('fleet_logistician','','dq97jmgl dq634idx')]
BONUS_MAIN={i:tex for tex,keys,_ in BONUSES for i in keys.split()}
BONUS_EDITOR={i:tex for tex,_,keys in BONUSES for i in keys.split()}
SPECIAL.update(BONUS_MAIN)
SPECIAL.update({'dqd1hluq':'tech_starbase_5','dqwm85a6':'tech_starbase_1','dqeg5k1g':'tech_starbase_1',
                'dqxnnz4t':'energy','dqnolw5a':'energy'})
def bind_bonuses(m,icons):
    f=m/'interface/dtp_editor_windows.gui'
    seen=set()
    def sub(q):
        z=q[0];name=re.search('name="(\\w+)"',z)[1]
        if name not in BONUS_EDITOR:return z
        assert 'buttonText=' not in z and name not in seen
        seen.add(name)
        return re.sub(r'quadTextureSprite="[^"]+"','quadTextureSprite="'+icons[BONUS_EDITOR[name]]+'"',z)
    s=re.sub(r'effectbuttonType=\{[^\n]+',sub,rd(f))
    assert seen==set(BONUS_EDITOR),set(BONUS_EDITOR)-seen
    save(f,s)
# Keep the amount and its resource in the same scope as the home button.
GRANTS={
    'dq07fu30':('energy','энергии','energy','能量币'),
    'dqyure16':('minerals','минералов','minerals','矿物'),
    'dq1yag6k':('alloys','сплавов','alloys','合金'),
    'dq5hf22f':('influence','влияния','influence','影响力'),
    'dq186lib':('unity','единства','unity','凝聚力'),
    'dqtc1oy5':('consumer_goods','товаров','consumer goods','消费品')}
RUSSIAN={}
for pair,label in [
    ('dq3fh2br dqxumwle','Скорость %'),('dq9p7d0q dqk9stoz','Щиты %'),
    ('dqwymxh3 dql0kyo8','Броня %'),('dqb50so5 dqsm1e7x','Дальность %'),
    ('dqrh9ogg dqrwx6bi','Верфи %'),('dq07h1px dqyaer19','Лимит баз ед.'),
    ('dqgxh2y6 dqcifwz6','Расход флота %')]:
    a,b=pair.split()
    RUSSIAN[a]='• '+label;RUSSIAN[b]=label
def bonus_text(k,v,lang):
    if k in GRANTS:
        icon,ru,en,zh=GRANTS[k]
        amount='£'+icon+'£ §Y[From.dtp_amount]§!'
        if lang=='russian':return 'Выдать державе A '+amount+' ед. '+ru+'. Можно изменить количество на панели «Число».'
        if lang=='simp_chinese':return '向帝国 A 发放 '+amount+' '+zh+'。可在数字面板中调整数量。'
        return 'Give empire A '+amount+' '+en+'. Adjust the amount in the number panel.'
    if k in ('dqya60yi','dqfn3wxs'):
        n=1 if k=='dqfn3wxs' else 0
        lead={'russian':['Выдать державе A','Выдать каждому игроку'],
              'simp_chinese':['给予帝国 A','给予每位玩家']}.get(lang,['Give empire A','Give every human player'])[n]
        labels={'russian':['энергии','минералов','сплавов','влияния','единства'],
                'simp_chinese':['能量币','矿物','合金','影响力','凝聚力']}.get(lang,['energy','minerals','alloys','influence','unity'])
        icons=['energy','minerals','alloys','influence','unity']
        resources='\\n'.join('£'+a+'£ '+b+' '+c for a,b,c in zip(icons,['5000','5000','2000','300','1000'],labels))
        return lead+'\\n'+resources+('\\n\\n$dtp_note_humans$' if n else '')
    if k in RUSSIAN and lang=='russian':return '            '+RUSSIAN[k]
    if k in ('dq07h1px','dqyaer19') and lang not in ('russian','simp_chinese'):
        return '            '+('* ' if k=='dq07h1px' else '')+'Starbase cap'
    return v


def glyphs(m):
    # A basename-only alias in the old shortener merged two unrelated food.dds files.
    f=m/'interface/dtp_gameicons.gfx';s=rd(f)
    old='name = "'+COLLISION+'"\n\t\ttextureFile = "gfx/interface/icons/traits/leader_trait_icons/food.dds"'
    assert s.count(old)==1 and s.count('name = "'+COLLISION+'"')==2
    s=s.replace(old,old.replace(COLLISION,LEADER))
    pairs=re.findall(r'(?i)name = "(GFX_dtp_\w+)"\s*textureFile = "([^"]+)"',s)
    assert len(pairs)==len(dict(pairs))
    save(f,s)
    # Build these aliases from the shipped file, never from an assumed install path.
    directory={Path(v).stem:k for k,v in pairs if '/dtp/res/' in v}
    game_names={'slot_available','resolution_create_council','auth_imperial','menu_icon_edicts',
                'icon_council','leviathans_small','species_right_citizenship'}
    for stem in game_names | set(SCENES.values()) | set(BONUS_EDITOR.values()) | set(BONUS_MAIN.values()) | {"tech_starbase_1","tech_starbase_5"}:
        matches=[k for k,v in pairs if Path(v).stem==stem]
        assert len(matches)==1,stem
        directory[stem]=matches[0]
    assert directory['food']==COLLISION
    for target in [FLEET,PLANET,'GFX_ship_size_colonizer']:
        assert any('"'+target+'"' in rd(p) for p in (m/'interface').glob('dtp*windows.gui'))
        directory[target]=target
    return directory
def replace_leader(m):
    p=m/'interface/dtp_editor_windows.gui'
    s=rd(p)
    en='\n'.join(rd(f) for f in (m/'localisation/english').glob('*.yml'))
    tips=set(re.findall(r'(?m)^ (\w+):0 "§Y\$leader_trait_farming_focus(?:_\d+)?\$',en))
    assert len(tips)==3,tips
    selected=[]
    def repl(q):
        line=q[0]
        if COLLISION in line and any('tooltipText="'+k+'"' in line for k in tips):
            selected.append(line);return line.replace(COLLISION,LEADER)
        return line
    s=re.sub('effectbuttonType=\\{[^\\n]+',repl,s)
    assert len(selected)==3
    save(p,s)
def repeat_ids(m,controls):
    # Resolve each repeat operation from its real visibility condition (not its grid index).
    buttons=defs(m/'common/button_effects','dtp_buttons*.txt')
    triggers=defs(m/'common/scripted_triggers','dtp_scripted_triggers*.txt')
    result={}
    for l in controls:
        if not re.search(r'GFX_dtp_ib_(?:go|n)_repeat"',l):continue
        k=re.search('buttonText="(\\w+)"',l)[1]
        effect=re.search('effect="(\\w+)"',l)[1]
        pot=buttons[effect].split('allow =')[0]
        expanded=re.sub(r'\b(dz\w+) = yes',lambda q:triggers[q[1]],pot)
        slot=re.findall(r'which = dtp_lastres value = (\d+) ',expanded)
        assert len(slot)==1,(k,pot)
        assert 1<=int(slot[0])<=19 and k not in result,k
        result[k]=RESOURCE[int(slot[0])-1]
    assert len(result)==102 and set(result.values())==set(RESOURCE)
    return result
def localize(m,repeat):
    for folder in (m/'localisation').iterdir():
        seen=set()
        def patch(q):
            k,body=q.groups()
            if k=='dqoi186k':body=body.replace('12.4.0','12.4.1')
            elif k=='dq1hx9of':body='£nanites£  '+body.strip()
            elif k in repeat:
                assert body.count('[From.dtp_lastamt]')==1 and '£' not in body
                body=body.replace('[From.dtp_lastamt]','[From.dtp_lastamt] £'+repeat[k]+'£')
            elif k in SCENES:
                pad=8 if folder.name=='russian' and k in ('dq73j6j7','dqvznduu') else 2
                return ' '+k+':0 "'+' '*pad+body.strip()+'"'
            elif k=='dqbbt1kq' and folder.name=='simp_chinese':
                return ' '+k+':0 "   A从B获得3项科技"'
            else:return ' '+k+':0 "'+bonus_text(k,body,folder.name)+'"'
            seen.add(k)
            return ' '+k+':0 "'+body+'"'
        for f in folder.glob('*.yml'):
            s=rd(f);r=re.sub(r'(?m)^ (\w+):0 "(.*)"$',patch,s)
            if r!=s:save(f,r)
        assert seen==set(repeat)|{'dq1hx9of','dqoi186k'},folder
def new_entry(m):
    # Reuse the State editor dispatcher. Opening the catalogue grants no items.
    p=m/'common/button_effects/dtp_orbit.txt';s=rd(p)
    section=re.search(r'(?ms)^dtp_o_leader = \{.*?^\}',s)[0]
    assert section.count('which = dtp_edtab value = 11')==1 and 'dtp_o_relics =' not in s
    ev=rd(m/'events/dtp_events.txt')
    assert 'custom_gui = "dtp_ed_win_17"' in ev and 'which = dtp_edtab value = 17' in ev
    clone=section.replace('dtp_o_leader','dtp_o_relics').replace('which = dtp_edtab value = 11','which = dtp_edtab value = 17')
    save(p,s.rstrip()+'\n\n'+clone+'\n')
    for lang in (m/'localisation').iterdir():
        f=lang/('dtp_orbit_l_'+lang.name+'.yml')
        texts={
           'russian':('Реликвии и экспонаты','Открыть коллекцию державы A. В каталоге зелёная рамка показывает имеющиеся реликвии. Нажатие на такую реликвию заберёт её.'),
           'english':('Relics & specimens','Open the collection of empire A. A green border marks relics already owned. Clicking one of those relics removes it.'),
           'simp_chinese':('遗珍与样本','打开帝国 A 的收藏。绿色边框表示已拥有的遗珍。点击此类遗珍会将其移除。')}
        a,b=texts.get(lang.name,texts['english'])
        save(f,rd(f).rstrip()+'\n dtp_o_relics:0 "'+a+'"\n dtp_o_relics_tt:0 "'+b+'"\n')
def enter_gui(s):
    anchor=next(l for l in s.splitlines() if 'name="dtp_o_tech"' in l)
    assert 'name="dtp_o_relics"' not in s and s.count(anchor)==1
    _,y,_,h=map(int,re.findall(r'[xy]=(-?\d+)',anchor)[:4])
    footer=next(l for l in s.splitlines() if 'name="dqfgfr6d"' in l)
    end=int(re.search(r'position=\{x=-?\d+ y=(-?\d+)',footer)[1])
    gap=4 if h==36 else 3
    top=y+h+gap
    hh=end-gap-top
    assert 25<=hh<=32,(hh,end,top)
    new=('effectbuttonType={name="dtp_o_relics" position={x=-58 y=%s} size={x=256 y=%s} '
         'quadTextureSprite="GFX_dtp_btn_win" font="cg_16b" buttonText="dtp_o_relics" '
         'effect="dtp_o_relics" tooltipText="dtp_o_relics_tt" clicksound=interface}'%(top,hh))
    return s.replace(anchor,anchor+'\n'+new)


def gui(m,icons):
    f=m/'interface/dtp_planet_editor.gui';s=rd(f)
    assert 'name="dtp_v41_' not in s
    added=collections.Counter()
    def sub(match):
        z=match[0]
        attr=dict(re.findall('([a-zA-Z]+)="([^"]+)"',z))
        name=attr['name'];spr=attr['quadTextureSprite'][8:];fx=attr['effect']
        x,y,w,h=map(int,re.findall(r'[xy]=(-?\d+)',z)[:4])
        section=re.fullmatch(r'(nav|tile|banner_)([356])(?:_on)?',spr)
        ib=re.fullmatch(r'ib_([^_]+)_(.+)',spr)
        if spr in ['ico5','ico6']:
            return z.replace(attr['quadTextureSprite'],icons[SECTION[spr[-1]]])
        size=min(20,h-4);cx=16
        target=SPECIAL.get(name)
        if section:
            part,index=section.groups()
            target=SECTION[index];cx=24 if part=='banner_' else 20
            size=22 if part!='nav' else 20
        elif ib:
            style,role=ib.groups()
            if role=='nanites':
                assert attr['buttonText']=='dq1hx9of'
                return z.replace('GFX_dtp_'+spr,'GFX_dtp_'+STYLES[style])
            if not target:target=NATIVE.get(role)
            if role=='gavel' and style in ('on','n') and name!='dqbjbajj':
                target='menu_icon_edicts'
            if target:
                z=z.replace('GFX_dtp_'+spr,'GFX_dtp_'+STYLES[style])
        if target is None:return z
        if name in BONUS_MAIN:cx=15;size=18
        if name in ('dtp_o_tech','dtp_o_leader'):cx=13;size=16
        # The original button handles clicks on the entire row, including this icon.
        tip=(' tooltipText="'+attr['tooltipText']+'"') if 'tooltipText' in attr else ''
        iw=ih=size
        if name in SCENES:
            iw,ih,cx=42,14,26
        ix=x+cx-iw//2;iy=y+(h-ih)//2
        assert x<=ix and ix+iw<=x+w and y<=iy and iy+ih<=y+h
        overlay=('effectbuttonType={name="dtp_v41_%s" position={x=%s y=%s} size={x=%s y=%s} '
            'quadTextureSprite="%s" effect="%s"%s alwaysTransparent=yes}'%
            (name,ix,iy,iw,ih,icons[target],fx,tip))
        added[target]+=1
        return z+'\n'+overlay
    s=re.sub(r'effectbuttonType=\{[^\n]+',sub,enter_gui(s))
    assert added['menu_icon_edicts']==16 and added['energy']>=9,added
    save(f,s)
    # Both kinds of planet window use the same native class sprite as the editor.
    pe=m/'interface/dtp_planet_windows.gui'
    if pe.exists():
        p=rd(pe);assert p.count('quadTextureSprite="GFX_dtp_ico5"')==14
        save(pe,p.replace('quadTextureSprite="GFX_dtp_ico5"','quadTextureSprite="'+PLANET+'"'))
    return added
def fit_native(mod,refs):
    # The compact pass compressed height only. Restore the aspect ratio inside each
    # existing slot. Do not move the owning button, border, status tag or label.
    changed=collections.Counter()
    def fit(q):
        z=q[0];alias=re.search(r'quadTextureSprite="([^"]+)"',z)[1]
        if alias not in refs and not alias.startswith(('GFX_planet_type_','GFX_colony_type_','GFX_ship_size_')):return z
        x,y,w,h=map(int,re.findall(r'[xy]=(-?\d+)',z)[:4])
        target=w
        if refs.get(alias,'').startswith('gfx/event_pictures/'):
            # Both original 3:1 preview sizes use whole-pixel rounding.
            if w>3*h+2:target=3*h
        elif w!=h:
            assert w>h and w<=34,(alias,w,h)
            target=h
        if w==target:return z
        changed['picture' if w>34 else 'icon']+=1
        return z.replace(f'position={{x={x} y={y}}} size={{x={w} y={h}}}',f'position={{x={x+(w-target)//2} y={y}}} size={{x={target} y={h}}}')
    for p in (mod/'interface').glob('dtp*.gui'):
        s=rd(p);out=re.sub(r'effectbuttonType=\{[^\n]+',fit,s)
        if out!=s:save(p,out)
    print(mod.name,'recentered',dict(changed))


def apply(mods):
    m=mods[0]
    icons=glyphs(m)
    replace_leader(m)
    bind_bonuses(m,icons)
    repeat=repeat_ids(m,rd(m/'interface/dtp_planet_editor.gui').splitlines())
    localize(m,repeat)
    new_entry(m)
    ref=None
    refs=dict(re.findall(r'(?i)name = "(GFX_dtp_\w+)"\s*textureFile = "([^"]+)"',rd(m/'interface/dtp_gameicons.gfx')))
    for mod in mods:
        counts=gui(mod,icons)
        fit_native(mod,refs)
        if ref is None:ref=counts
        else:assert ref==counts
        for f in (mod/'descriptor.mod',mod.parent/(mod.name+'.mod'),mod/'README.txt'):
            if f.is_file():save(f,rd(f).replace('12.4.0','12.4.1'))
    print('DTP 12.4.1 • bound',sum(ref.values()),'native overlays,',len(repeat),'repeat icons, unique leader food key')
if __name__=='__main__':apply([Path(p)for p in sys.argv[1:]])

