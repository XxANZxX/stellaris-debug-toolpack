#!/usr/bin/env python3
"""Catalog powered by the existing DTP modifiers, picker and action journal.
Indices 1..98 are managed DTP modifiers. Stock and native modifiers are
deliberately outside the cancellation allowlist. No polling, no stored lists of objects."""
from pathlib import Path
from review42 import rd,save,sub1,block,cv,sv,element
import re,collections
from typing import NamedTuple
class Item(NamedTuple):
    i:int
    cat:int
    page:int
    slot:int
    key:str
    pct:bool
    names:tuple
def fix_labels(k,names):
    fallback={
    'hero_redivivus':('Возрождённый герой','Hero Redivivus','英雄再临'),
    'support_the_revolution':('Поддержка революции','Revolution support','支持革命'),
    'horror_study_trophy':('Жуткая масса • изучение','Horrific mass • study','恐怖物质 • 研究'),
    'horror_deify_trophy':('Жуткая масса • обожествление','Horrific mass • deification','恐怖物质 • 神化'),
    'slaves_defected':('Побег рабов','Escaped slaves','奴隶出逃'),
    'bunkbeds_deployed':('Караванщики • двухъярусные кровати','Caravaneers • bunk beds','行商 • 双层床'),
    'tupperware_deployed':('Караванщики • контейнеры для еды','Caravaneers • food containers','行商 • 食品容器'),
    'atmospheric_deodorizer_deployed':('Караванщики • очиститель воздуха','Caravaneers • air freshener','行商 • 大气除臭剂'),
    'planet_sanctuary_exhibits':('Заповедник • выставка артефактов','Sanctuary • artifact exhibition','保护区 • 文物展览'),
    'gave_up_pop':('Передача населения','Population surrendered','交出人口'),
    'gave_up_pop_xenophile':('Передача населения • ксенофилы','Population surrendered • xenophile','交出人口 • 亲外'),
    'gave_up_pop_xenophobe':('Передача населения • ксенофобы','Population surrendered • xenophobe','交出人口 • 排外'),
    'planet_myrmeku_seal_colony':('Мирмики • изоляция колонии','Myrmeku • sealed colony','蚁群 • 封锁殖民地'),
    'planet_myrmeku_upgrade_robots':('Мирмики • улучшение роботов','Myrmeku • robot upgrades','蚁群 • 升级机器人'),
    'planet_myrmeku_pest_control':('Мирмики • борьба с вредителями','Myrmeku • pest control','蚁群 • 害虫防治'),
    'shroud_neg_stability':('Проклятие Покрова • стабильность','Shroud curse • stability','虚境诅咒 • 稳定度'),
    'eater_unhappiness_planet_1_gestalt':('Покров поглотил население • 1, гештальт','Shroud-eaten population • 1, gestalt','虚境吞噬人口 • 1，格式塔'),
    'eater_unhappiness_planet_2':('Покров поглотил население • 2','Shroud-eaten population • 2','虚境吞噬人口 • 2')}
    if k.startswith('culture_shock_'):
        age=k[14:-4]
        r,e,z={
        'stone':('каменный век','Stone Age','石器时代'),'bronze':('бронзовый век','Bronze Age','青铜时代'),'iron':('железный век','Iron Age','铁器时代'),
        'late_medieval':('средневековье','Late Middle Ages','中世纪晚期'),'renaissance':('Ренессанс','Renaissance','文艺复兴时期'),
        'steam':('век пара','Steam Age','蒸汽时代'),'industrial':('индустриальный век','Industrial Age','工业时代'),
        'machine':('век машин','Machine Age','机器时代'),'atomic':('атомный век','Atomic Age','原子时代'),'early_space':('выход в космос','Early Space Age','早期太空时代')}[age]
        return ('Культурный шок • '+r,'Culture shock • '+e,'文化冲击 • '+z)
    return fallback.get(k,names)


def catalog(m):
    loc=[]
    for lang in ['russian','english','simp_chinese']:
        loc.append(dict(re.findall(r'(?m)^ (\w+):0 "(.*)"$','\n'.join(rd(f) for f in (m/'localisation'/lang).glob('*.yml')))))
    mods=re.findall(r'(?m)^(dtp_(uc|uf|up|inc)_\w+) = \{\s*\w+ = ([-.\d]+)',rd(m/'common/static_modifiers/dtp_static_modifiers.txt'))
    assert len(mods)==98
    out=[]
    def add(key,pct,names):
        j=sum(r.cat==c for r in out)
        out.append(Item(1+len(out),c,j//20+1,j%20+1,key,pct,tuple(x.strip() for x in fix_labels(key,names))))
    for c,typ in enumerate(['uc','up','uf','inc','inc'],1):
        for k,t,v in mods:
            if typ!=t:continue
            assert v in ('1','0.01')
            add(k if c!=5 else k[8:],v=='0.01',[re.split(r'[:：]| — | - ',d[k])[-1] for d in loc])
    acts={int(q[2]):q[1] for p in (m/'common/button_effects').glob('dtp_buttons*') for l in re.split(r'(?m)^\}',rd(p)) if(q:=re.search(r'(?ms)^(\w+) = \{.*?which = dtp_act\s+value = (\d+)',l))}
    c=6
    s=rd(m/'events/dtp_dispatch_04.txt')
    for q in re.finditer(r'event_target:dtp_t\s*=\s*\{\s*add_modifier\s*=\s*\{\s*modifier\s*=\s*((?!dtp)\w+)\s+days\s*=\s*-1',s):
        a=int(re.findall(r'dtp_act value = (\d+)',s[:q.start()])[-1])
        names=[d[acts[a]] for d in loc]
        names[1]={'whisperers_psychosis':"Whisperers’ Psychosis",'left_galactic_community':'Left the Galactic Community'}.get(q[1],names[1])
        add(q[1],False,names)
    assert len(out)==len(set(r.key for r in out))==141
    c=7
    # Reuse the game keys and existing translations. Deduplicate alternative
    # editor routes to the same modifier by using only the two primary tables.
    raw='\n'.join(rd(m/f'events/dtp_dispatch_{x}.txt') for x in [13,14])
    pairs=re.findall(r'which = dtp_act value = (\d+)\s*\}\s*\}\s*\}\s*event_target:dtp_p\s*=\s*\{\s*if\s*=\s*\{\s*limit = \{\s*has_modifier = (\w+)\s*\}\s*remove_modifier = (\w+)',raw)
    assert len(pairs)==370
    for a,key,remove in pairs:
        assert key==remove and not key.startswith('dtp_')
        # Some short original labels are ellipsized. Refer to the same vanilla
        # key that the editor uses in other locales for the full name.
        words=[d[acts[int(a)]].strip()for d in loc]
        if '$'+key+'$' in words:words=['$'+key+'$' if v.endswith(('…','...')) else v for v in words]
        add(key,False,words)
    assert len(out)==len(set(r.key for r in out))==511
    return out
def fr(t):return 'from = { '+t+' }'
def cond(test,body):return 'if = { limit = { '+test+' } '+body+' }'
def choice(pairs):
    return '\n    '.join(('else_' if i else '')+cond(t,b) for i,(t,b) in enumerate(pairs))
def OR(*args):return 'OR = { '+' '.join(args)+' }'
def AND(*args):return 'AND = { '+' '.join(args)+' }'
def inv(t):return 'NOT = { '+t+' }'
def define(key,body):return key+' = {\n    optimize_memory\n    '+body+'\n}\n'
def gv(k,n,op='='):return cv('dtp_g_'+k,n,op)
def gs(k,n):return sv('dtp_g_'+k,n)
def cat(n):return gv('cat',n)
def per(p):return 'dxcyym2 = { P = '+p+' }'
def cmd(n):return cv('dtp_u_cmd',n)
def kind(n,op='='):return cv('dtp_b_kind',n,op)
def item(n):return gv('item',n)
def perm(n):return per({2:'planet',3:'fleet',7:'planet'}.get(n,'res'))
def slot(r):return cat(r.cat)+' '+gv('page',r.page)
def counter(i):return 'dtp_g_n'+str(i)
def owned(c,test):
    if c==2:return 'any_owned_planet = { '+test+' }'
    if c==3:return 'any_owned_fleet = { '+test+' }'
    return test
def runat(c,body,grant=False):
    if c in [2,3]:
        pool='planet' if c==2 else 'fleet'
        lim='limit = { '+target[c]+' } ' if grant else ''
        return 'every_owned_'+pool+' = { '+lim+body+' }'
    return body
def has(r):return 'has_modifier = '+r.key
def seen(r):return owned(r.cat,has(r))
def general(r):return 'dtp_g_change = { M = '+r.key+' }'
def anypage(c):return OR(*(cat(n)for n in c))
def same(r):return fr(item(r.i))
def guard(t):return 'custom_tooltip = { fail_text = dtp_g_need '+t+' }'
base='has_country_flag = dtp_open'
roles=OR(per('res'),per('planet'),per('fleet'))
allrights=per('res')+' '+per('planet')+' '+per('fleet')
open19=fr(base+' '+cv('dtp_tab',19))
here='dtp_g_view = yes'
vseat='dtp_v_seat = yes'
pick='dtp_b_live = yes '+fr(kind(7,'>='))
managed=gv('cat',4,'<=')
target={2:'is_colony = yes',3:inv(OR('has_fleet_flag = dtp_marker','has_fleet_flag = dtp_beacon','has_fleet_flag = dtp_pick_tool'))}
defaults={1:10,2:10,3:10,4:100,5:1000,6:1,7:1}
sets={1:[-50,-25,-10,-5,1,5,10,25,50,100],2:[-50,-25,-10,-5,1,5,10,25,50,100],3:[-50,-25,-10,-5,1,5,10,25,50,100],4:[-500,-100,-10,-1,1,10,50,100,500,1000],5:[1,10,50,100,250,500,1000,2500,5000,10000]}
years=[1,3,5,10,20,50,100,0]
def triggers(rows):
    mode=OR(AND(kind(7),gv('mode',0)),AND(kind(8),gv('mode',1),managed))
    role=OR(*[AND(cat(i),perm(i)) for i in range(1,8)])
    lock=' '.join(gv(k,'dtp_g_lock_'+k)for k in ('amt','y','item','cat','page','mode'))
    validate=OR(AND(kind(9),item(0),allrights),AND(mode,role,gv('item',1,'>='),gv('item',511,'<=')))
    active=OR(*[owned(c,OR(*(has(r) for r in rows if r.cat in cats)))for c,cats in [(1,[1,4]),(2,[2]),(3,[3])]])
    s=[('dtp_g_view',open19),('dtp_g_access',fr(role)),('dtp_g_allowed',fr(kind(7,'>=')+' has_country_flag = dtp_b_wait')+' '+vseat+' '+fr(lock+' '+validate)),
        ('dtp_g_found',active)]
    # Only called at click/refresh/confirmation time, never in UI potential.
    apply=OR(fr(anypage([1,4,5])),AND(fr(cat(2)),owned(2,target[2])),AND(fr(cat(3)),owned(3,target[3])),AND(fr(cat(6)),OR(*(AND(same(r),inv(has(r))) for r in rows if r.cat==6))))
    page_filters=[]
    for j in range(1,20):
        page_filters.append(AND(fr(gv('page',j)),OR(*(AND(same(r),inv(has(r))) for r in rows if r.cat==7 and r.page==j))))
    # In a country context. Recheck ownership both on preview and before grant.
    apply=OR(apply,AND(fr(cat(7)),'exists = capital_scope','capital_scope = { exists = owner owner = { is_same_value = prevprev } is_colony = yes '+OR(*page_filters)+' }'))
    canclear=OR(*(AND(same(r),seen(r)) for r in rows if r.cat<=4))
    candidate=OR(fr(inv(kind(7,'>='))),AND(fr(kind(7)),apply),AND(fr(kind(8)),canclear),AND(fr(kind(9)),'dtp_g_found = yes'))
    s.append(('dtp_g_candidate',candidate))
    return '\n'.join(define(n,b.replace(' AND = { from = {','\n        AND = { from = {').replace(' has_modifier = dtp_','\n            has_modifier = dtp_'))for n,b in s)
def actions(rows):
    s=[define('dtp_g_change','''if = { limit = { has_modifier = $M$ } remove_modifier = $M$ }
    if = {
        limit = { from = { check_variable = { which = dtp_b_kind value = 7 } } }
        set_variable = { which = dtp_tv value = from.dtp_g_amt }
        set_variable = { which = dtp_ty value = from.dtp_g_y }
        if = { limit = { check_variable = { which = dtp_ty value = 0 } }
            add_modifier = { modifier = $M$ days = -1 multiplier = dtp_tv }
        }
        else = { add_modifier = { modifier = $M$ days = 360 time_multiplier = dtp_ty multiplier = dtp_tv } }
    }'''),
    define('dtp_g_native','''if = {
        limit = { NOT = { has_modifier = $M$ } }
        set_variable = { which = dtp_ty value = from.dtp_g_y }
        if = { limit = { check_variable = { which = dtp_ty value = 0 } }
            add_modifier = { modifier = $M$ days = -1 }
        }
        else = { add_modifier = { modifier = $M$ days = 360 time_multiplier = dtp_ty } }
    }''')]
    scans=[]
    for c,h in [(1,1),(1,2),(2,1),(2,2),(3,1),(4,1)]:
        row=[r for r in rows if (r.cat,r.page)==(c,h)]
        b='\n        '.join(cond(seen(r),fr('change_variable = { which = '+counter(r.slot)+' value = 1 }')) for r in row)
        scans.append((slot(row[0]),'every_country = { limit = { dx0wny0 = yes }\n        '+b+'\n    }'))
    s.append(define('dtp_g_scan','\n    '.join(sv(counter(i),0)for i in range(1,21))+'\n    '+choice(scans)))
    wipe=[]
    for c,cats in ((1,[1,4]),(2,[2]),(3,[3])):
        b='\n        '.join(cond(has(r),'remove_modifier = '+r.key) for r in rows if r.cat in cats)
        wipe.append(runat(c,b))
    s.append(define('dtp_g_wipe','\n    '.join(wipe)))
    cases=[(fr(kind(9)),'dtp_g_wipe = yes')]
    for c in range(1,8):
        branches=[]
        for r in rows:
            if r.cat!=c:continue
            if c==5:action=sv('dtp_amt','from.dtp_g_amt')+' add_resource = { '+r.key+' = 1 mult = dtp_amt }'
            elif c==7:action='capital_scope = { dtp_g_native = { M = '+r.key+' } }'
            elif c==6:action='dtp_g_native = { M = '+r.key+' }'
            elif c in (2,3):
                action='if = { limit = { '+fr(kind(7))+' } '+runat(c,general(r),True)+' } else = { '+runat(c,cond(has(r),'remove_modifier = '+r.key))+' }'
            else:action=general(r)
            branches.append((same(r),action))
        if c==7:
            branches=[(fr(gv('page',j)),choice(branches[(j-1)*20:j*20]))for j in range(1,20)]
        s.append(define('dtp_g_payload_'+str(c),choice(branches)))
        cases.append((fr(cat(c)),'dtp_g_payload_'+str(c)+' = yes'))
    s.append(define('dtp_g_one',choice(cases)))
    s.append(define('dtp_g_finish','''if = {
        limit = { dtp_b_live = yes dtp_g_allowed = yes from = { check_variable = { which = dtp_b_total value > 0 } } }
        dtp_b_verify = yes
        if = { limit = { from = { has_country_flag = dtp_b_changed } } dtp_b_snapshot = yes }
        else = {
            every_country = {
                limit = { has_country_flag = dtp_b_member dtp_b_eligible = yes }
                dtp_g_one = yes
                log = "DTP GRANT actor=[From.GetName] target=[This.GetName] op=[From.dtp_b_kind] id=[From.dtp_g_item] amount=[From.dtp_g_amt] years=[From.dtp_g_y]"
            }
            from = {
                set_variable = { which = dtp_last_code value = 126 }
                if = { limit = { check_variable = { which = dtp_b_kind value >= 8 } } set_variable = { which = dtp_last_code value = 127 } }
                set_variable = { which = dtp_last_ok value = 1 }
                set_variable = { which = dtp_v_last value = dtp_b_total }
            }
            dtp_u_push = yes
            from = { dtp_b_leave = yes dtp_g_scan = yes }
        }
    }
    else = { from = { if = { limit = { has_country_flag = dtp_b_wait } dtp_b_leave = yes } } }'''))
    return s

def dispatch(rows):
    # Work in the dtpu.2 country scope, FROM is the operator. Settings can only
    # change while in tab 19. The picker locks every field on entry.
    lock=' '.join(gs('lock_'+k,'dtp_g_'+k) for k in ('amt','y','item','cat','page','mode'))
    start=fr(sv('dtp_b_return',19)+' '+sv('dtp_tab',18)+' '+sv('dtp_b_skip',0)+' set_country_flag = dtp_b_wait remove_country_flag = dtp_v_custom remove_country_flag = dtp_v_edit remove_country_flag = dtp_b_changed '+lock)
    pickbody=start+' '+cond(kind(7),sv('dtp_u_cmd',116)+' dtp_v_fill = yes')+' else = { dtp_b_snapshot = yes }'
    d=[define('dtp_g_select',pickbody)]
    def config(i):
        return catset(i)+' dtp_g_scan = yes'
    def catset(i):
        return gs('cat',i)+' '+gs('page',1)+' '+gs('amt',defaults[i])+(' '+gs('mode',0) if i>=5 else '')+(' '+gs('y',5) if i>=6 else '')
    category=choice([(perm(c),catset(c))for c in [1,2,3]])
    home=sv('dtp_tab',19)+' '+gs('mode',0)+' '+gs('y',5)+'\n    '+category+'\n    dtp_g_scan = yes'
    cases=[(cmd(199),'dtp_g_finish = yes'),(cmd(180)+' '+fr(roles)+' '+vseat,home)]
    inside=[]
    for c in range(1,8):inside.append((cmd(180+c if c<7 else 194)+' '+perm(c),config(c)))
    inside.extend([(cmd(187),gs('mode',0)),(cmd(188)+' '+managed,gs('mode',1)+' dtp_g_scan = yes'),(cmd(189),'dtp_g_scan = yes'),(cmd(190),gs('page',1)+' dtp_g_scan = yes'),(cmd(191)+' '+anypage([1,2,6]),gs('page',2)+' dtp_g_scan = yes'),(cmd(192)+' '+allrights,itemset(0,9)),(cmd(193)+' '+gv('mode',0)+' '+gv('cat',5,'<=')+' '+cv('dtp_amount',1,'>='),gs('amt','dtp_amount'))])
    for i,step in enumerate([-5,-1,1,5]):
        inside.append((cmd(270+i)+' '+cat(7)+' '+gv('page',1-step,'>=')+' '+gv('page',19-step,'<='),'change_variable = { which = dtp_g_page value = '+str(step)+' }'))
    for key,vals in [(1,sets[1]),(4,sets[4]),(5,sets[5])]:
        for j,num in enumerate(vals):
            inside.append((cmd(200+key*10+j)+' '+(cat(key) if key>1 else gv('cat',3,'<='))+' '+gv('mode',0),gs('amt',num)))
    for j,num in enumerate(years):
        inside.append((cmd(260+j)+' '+inv(cat(5))+' '+gv('mode',0),gs('y',num)))
    d.append(define('dtp_g_settings',choice(inside)))
    # Page branches bound the number of item checks on the active page.
    pages=collections.defaultdict(list)
    for r in rows:pages[slot(r)].append((cmd(300+r.i),gs('item',r.i)))
    choose=choice([(k,choice(v)) for k,v in pages.items()])
    d.append(define('dtp_g_resolve',gs('item',0)+'\n    '+choose+'\n    '+cond(gv('item',0,'>'),sv('dtp_b_kind',7)+' '+cond(gv('mode',1),sv('dtp_b_kind',8))+' dtp_g_select = yes')))
    inner=cond(cv('dtp_u_cmd',300,'>')+' dtp_g_access = yes','dtp_g_resolve = yes')+' else = { dtp_g_settings = yes }'
    cases.append((here+' '+vseat+' '+fr(roles),inner))
    return d,choice(cases)
def itemset(i,k):return gs('item',i)+' '+sv('dtp_b_kind',k)+' dtp_g_select = yes'
def integrate(m,l,btn,router):
    f=m/'events/dtp_workshop.txt'
    t=rd(f);s=cmd(70);t=t.replace(s,cmd(199)+'\n                        '+s,1)
    s='        else_if = {\n            limit = { '+cmd(82)+' }'
    save(f,sub1(t,s,'        else_if = { limit = { '+cv('dtp_u_cmd',180,'>=')+' }\n    '+router+'\n        }\n'+s))
    f=m/'common/scripted_triggers/dtp_recipients.txt'
    t=rd(f)
    a=block(t,'dtp_b_allowed')
    t=sub1(t,a,a.replace('OR = {','OR = { dtp_g_allowed = yes ',1))
    # Limit old recipients exactly as before. When undoing a group, all
    # actual holders including AI are eligible, unless edited by the operator.
    a=block(t,'dtp_b_eligible')
    eligible=OR('dtp_v_eligible = yes',AND('dx0wny0 = yes',fr(kind(8,'>=')+' '+inv('has_country_flag = dtp_v_custom'))))
    save(f,sub1(t,a,define('dtp_b_eligible',eligible+' dtp_g_candidate = yes').strip()))
    f=m/'common/scripted_effects/dtp_groups.txt'
    t=rd(f);a=block(t,'dtp_v_page')
    save(f,sub1(t,a,sub1(a,'limit = { dx0wny0 = yes }','limit = { dx0wny0 = yes dtp_g_candidate = yes }')))
    f=m/'common/scripted_effects/dtp_workshop.txt'
    t=rd(f).replace(cv('dtp_last_code',125,'<='),cv('dtp_last_code',127,'<='))
    a=cv('dtp_last_code',125)
    save(f,sub1(t,a,a+' '+cv('dtp_last_code',126)+' '+cv('dtp_last_code',127)))
    t=rd(m/'common/button_effects/dtp_groups.txt')
    for num,words in ((126,('Выдача','Grant','发放')),(127,('Снятие DTP','DTP removal','移除 DTP'))):
        for name in ['dtp_u_ok125']+['dtp_u_row125_'+str(i) for i in range(1,9)]:btn.append(block(t,name).replace('125',str(num)))
        for j in range(1,9):
            l['dtp_u_log'+str(num)+'_'+str(j)]=tuple(w+'   •   '+v+' [dtp_log'+str(j)+'_actor.dtp_v_log'+str(j)+']' for w,v in zip(words,['держав','empires','帝国数']))
        l['dtp_u_log'+str(num)+'_ok']=tuple('   §G'+w+'§!    •    '+v+' [From.dtp_v_last]'for w,v in zip(words,['Держав','Empires','帝国数']))
    for folder in (m/'localisation').iterdir():
        j={'russian':0,'simp_chinese':2}.get(folder.name,1)
        p=folder/('dtp_recipients_l_'+folder.name+'.yml')
        save(p,re.sub(r'(?m)^ dtp_b_title:0 ".*"$',' dtp_b_title:0 "§Y'+['ПРОВЕРКА СПИСКА','REVIEW LIST','核对名单'][j]+'§!"',rd(p)))
def journal_gui(t):
    old=[q for q in t.splitlines()if re.search(r'name="dtp_u_(ok125|row125_\d)"',q)]
    assert len(old)==9
    return [q.replace('125',n) for n in ('126','127') for q in old]

def labels(l):
    def put(n,*v):l['dtp_g_'+n]=v
    put('home','Выдачи','Grants','发放')
    put('home_tt','Выбрать эффект и несколько держав. Здесь же можно проверить активные бонусы DTP и снять их. A и B не меняются.','Choose an effect and multiple empires. Inspect or remove active DTP bonuses here. A and B stay unchanged.','选择效果和多个帝国，也可查看或移除已生效的 DTP 加成。不会改变 A 和 B。')
    put('need','Проверьте права на раздел, доступ к списку и наличие получателей. Для общего сброса нужны ресурсы, планеты и флоты.','Check section permissions, list access and eligible recipients. A full reset requires Resources, Planets and Fleets.','请检查栏目权限、名单权限和可用对象。全部清除需要资源、行星和舰队权限。')
    put('grant','Выдать группе','Grant to group','批量发放')
    put('grant_tt','Выберите величину и срок, затем эффект. Список изначально пуст. Выдача произойдёт только после проверки имён.','Choose strength, duration and an effect. Start with an empty list and review all names before granting.','选择强度、期限和效果。从空名单开始，核对名称并确认后才会生效。')
    put('active','Активные • снять','Active • remove','生效中 • 移除')
    put('active_tt','Обновить число держав с каждым эффектом. Нажмите эффект, чтобы увидеть владельцев и снять его у всех или части из них. Для склада и игровых эффектов снятие недоступно.','Count empires with each effect. Click one to see current holders and remove it from any or all of them. Stock and game modifiers cannot be revoked here.','统计拥有各项效果的帝国。点击效果可核对名单，并对全部或部分帝国移除。库存和原版修正不可撤销。')
    put('refresh','Обновить','Refresh','刷新')
    put('refresh_tt','Пересчитать активные эффекты на этой странице. Число справа показывает державы, включая ИИ. Список не обновляется каждый игровой день.','Recount this page. The number on the right counts empires, including AI. There is no daily scan.','重新统计本页。右侧数字为包含 AI 在内的帝国数。不会每天自动扫描。')
    put('wipe','Снять всё DTP…','Remove all DTP…','移除全部 DTP…')
    put('wipe_tt','Показать все державы с модификаторами DTP. После подтверждения удалятся все 98 типов из каталога, включая штрафы и доход. Можно исключить державы. Игровые эффекты, остатки ресурсов, права и роли сохранятся.','Review empires with DTP modifiers. Confirm to clear all 98 catalog types, including penalties and income. You can exclude empires. Game effects, stock, permissions and roles stay intact.','查看具有 DTP 修正的帝国。确认后移除目录中的全部 98 类修正，包括惩罚和月收入。可排除帝国。原版效果、库存、权限和角色不变。')
    put('wipe_title','§RСнять все эффекты DTP из каталога§!   •   в том числе штрафы и ежемесячный доход','§RRemove all catalog DTP effects§!   •   includes penalties and monthly income','§R移除目录中所有 DTP 效果§!   •   包括惩罚和月收入')
    put('wipe_note','Державы, их планеты и флоты. Склад и игровые модификаторы сохранятся. Отмены нет.','Empires, their planets and fleets. Stock and native modifiers stay. Cannot be undone.','涉及帝国及其行星和舰队。保留库存和原版修正。无法撤销。')
    put('revoke','Снять у выбранных','Remove from selection','从选中帝国移除')
    put('revoke_tt','Снимает показанные модификаторы у держав из списка. Это затронет и ранее выданные через DTP эффекты. Восстановление только новой выдачей.','Remove the listed modifiers from these empires, including effects granted earlier through DTP. Reapply them manually to restore.','移除名单中帝国的指定修正，也会影响之前通过 DTP 发放的效果。只能重新发放来恢复。')
    put('execute','Подтвердить выдачу','Confirm grant','确认发放')
    put('execute_tt','Применить к каждой державе из списка один раз. Если состав изменился, потребуется новая проверка. Нажатие «Отмена» до выдачи ничего не меняет.','Apply once per listed empire. If the roster changes, review again. Cancel before applying to leave everything unchanged.','每个名单内帝国仅执行一次。名单变化时须重新核对。发放前可取消。')
    put('value_tt','Задать величину для каждого получателя. Единица указана в строке эффекта. Отрицательные значения меняют знак бонуса. До подтверждения ничего не применяется.','Set the amount per recipient. The effect row shows its unit. Negative values reverse the effect. No changes until confirmation.','设定每个对象的数值。单位见效果行。负值会反转效果。确认前不会生效。')
    put('years_tt','Задать срок для всех получателей. Год равен 360 игровым дням. Бессрочный эффект DTP можно снять на вкладке «Активные».','Set duration for all recipients. One year is 360 game days. Permanent DTP effects can be removed under Active.','对所有对象设置期限。每年为 360 个游戏日。永久 DTP 效果可在“生效中”移除。')
    put('read','Из «Числа»','Use keypad','采用面板')
    put('read_tt','Скопировать положительную сумму с панели «Число» в разделе ресурсов. Проверьте величину перед выдачей.','Copy the positive amount from the Resources keypad. Check the value before applying.','从资源数字面板复制正数。发放前请核对数值。')
    put('prev','‹   1','‹   1','‹   1')
    put('next','2   ›','2   ›','2   ›')
    put('page_tt','Открыть другую страницу той же категории. Величина и срок сохранятся.','View the other page of this category. Strength and duration stay unchanged.','切换该类别的页面。保留强度和期限。')
    put('entry_tt','Выдача открывает пустой список. В «Активных» нажмите эффект, чтобы проверить имена и снять его. Число справа — державы, а не количество объектов. Дубликат DTP заменяется.','Grant opens an empty roster. In Active, click an effect to review holders and remove it. Counts are empires, not objects. Replaces an existing DTP effect.','发放会打开空名单。在“生效中”点击效果可查看拥有者并移除。右侧为帝国数，并非对象数。已有 DTP 效果将被替换。')
    put('stock_tt','Разовая выдача каждой державе. Действуют игровые лимиты. Остатки нельзя надёжно отличить от заработанных ресурсов, поэтому общего списания нет.','Give each empire a one-time amount, subject to game limits. Unspent grants cannot be distinguished from earned resources, so no mass debit is available.','每个帝国一次性获得指定数量，受游戏上限约束。无法区分剩余赠品与正常收入，因此不提供批量扣回。')
    put('native_tt','Игровой модификатор с фиксированной силой. Державы с таким эффектом исключаются. DTP не снимает игровые модификаторы через общий сброс.','Native modifier at fixed strength. Empires already affected are excluded. The DTP reset leaves game modifiers intact.','原版修正强度固定。排除已有该修正的帝国。DTP 批量移除不会影响原版修正。')
    put('remove_note','§RСнятие§!    •    В списке текущие владельцы. Можно исключить лишних. Отмены нет.','§RRemove§!    •    Review current holders. Exclude anyone you want to keep. No undo.','§R移除§!    •    核对当前拥有者。可以排除部分帝国。无法撤销。')
    put('none','§gЧисло справа — сколько держав уже получают эффект. Выберите строку, затем получателей.§!','§gThe count shows empires already affected. Pick a row, then choose recipients.§!','§g右侧数字为效果生效的帝国数。选择效果行，再选择发放对象。§!')
    put('show','§HНажмите эффект с ненулевым числом держав, чтобы увидеть имена и перейти к снятию.§!','§HClick an effect with at least one holder to see the names and start removal.§!','§H点击数字大于零的效果，查看名单并移除。§!')
    put('info','Снятие касается только DTP. Уже полученные ресурсы, игровые эффекты и роли сохранятся.','Removal is limited to DTP. Earned resources, game effects and roles stay intact.','只移除 DTP 效果。保留已有资源、原版效果与角色。')
    put('vanilla','§HФиксированная сила§!   •   Без повторного наложения и общей отмены.','§HFixed strength§!   •   No stacking or bulk removal.','§H强度固定§!   •   不叠加，无法批量撤销。')
    put('stock_note','§YРазово§!   •   С учётом лимита склада. Автоматического списания нет.','§YOne time§!   •   Subject to storage limits. No automatic reversal.','§Y一次性§!   •   受库存上限约束，不自动扣回。')
    put('force','Величина','Value','数值')
    put('time','Срок','Duration','期限')
    for j,y in enumerate(years):
        l['dtp_g_y'+str(j)]=tuple(str(y)+q for q in (' г.',' y',' 年'))if y else ('Бессрочно','Permanent','永久')
    for i,words in enumerate([('Державы','Empires','帝国'),('Колонии','Colonies','殖民地'),('Флоты','Fleets','舰队'),('Доход','Income','月收入'),('Склад','Stock','库存'),('Игровые','Game effects','原版修正'),('Столицы','Capitals','首都')],1):
        l['dtp_g_cat'+str(i)]=words
    scope=[('каждой державе','each empire','每个帝国'),('всем колониям держав','all owned colonies','所有殖民地'),('всем флотам держав, включая гражданские','all owned fleets, including civilian','所有舰队，包括民用舰队'),('каждой державе в месяц','monthly per empire','每个帝国每月'),('каждой державе разово','once per empire','每个帝国一次'),('игровой эффект державы','native empire modifier','帝国原版修正'),('столицам держав','current capitals','各帝国当前首都')]
    for c,words in enumerate(scope,1):
        l['dtp_g_cat'+str(c)+'_tt']=('Открыть категорию. Область действия — '+words[0]+'. Величина сменится на исходную для категории.','Open this category for '+words[1]+'. Strength resets to its category default.','切换至此类别，范围为'+words[2]+'。数值将恢复为该类别默认值。')
    put('cap_tt','Выбрать игровой модификатор для текущих столиц. По одной планете на державу. Прежние эффекты сохраняются. Уникальные события могут требовать особых условий. Общей отмены нет.','Choose a native modifier for current capitals, one planet per empire. Existing effects remain. Event modifiers may need special conditions. No bulk undo.','为每个帝国的当前首都选择一项原版修正。每个帝国仅一颗行星。保留现有效果。事件修正可能有特殊条件。无法批量撤销。')
    put('capital_info','§HСтолица на момент выдачи§!   •   Игровой эффект. Без общей отмены.','§HCapital at confirmation§!   •   Native effect. No bulk undo.','§H以确认时的首都为准§!   •   原版效果。无法批量撤销。')
    put('cap_warn','Одна столица на державу. Событийные модификаторы могут требовать особых условий.','One capital per empire. Event modifiers may require special conditions.','每个帝国仅一颗首都星球。事件修正可能需要特殊条件。')
    put('cap_num','Страница [From.dtp_g_page] / 19','Page [From.dtp_g_page] / 19','第 [From.dtp_g_page] / 19 页')
    return scope

def gifts(m,l):
    rows=catalog(m);scope=labels(l)
    b=[];geo=[];defs=set()
    route,router=dispatch(rows)
    integrate(m,l,b,router)
    def control(n,x,y,w,h,style,potential,code=0,tt=None,allow='',bt=None):
        assert n not in defs,n
        defs.add(n)
        k='dtp_g_'+n
        fx='hidden_effect = { '+fr(sv('dtp_u_cmd',code)+' country_event = { id = dtpu.1 }')+' }' if code else ''
        b.append(k+' = {\n    potential = { '+potential+' }\n    allow = { '+(guard(allow) if allow else 'always = yes')+' }\n    effect = { '+fx+' }\n}')
        geo.append((k,x,y,w,h,style,bt or k,'dtp_g_'+(tt or n+'_tt')if code else '',not code))
    control('home',-90,66,136,35,'btn_go',fr(base+' '+roles),180,allow=vseat)
    live=here+' '+fr(gv('mode',0));active=here+' '+fr(gv('mode',1))
    for c in range(1,8):
        name='cat'+str(c)
        for pickmode in [0,1]:
            show=here+' '+fr(cat(c)if pickmode else inv(cat(c)))
            control(name+('_on' if pickmode else ''),-668+124*(c-1),151,120,34,'btn_on' if pickmode else 'btn',show,180+c if c<7 else 194,name+'_tt',fr(perm(c)),'dtp_g_'+name)
        who=scope[c-1]
        note=[]
        for i,v in enumerate(who):
            p=('§YВЫДАТЬ§!   •   ','§YGRANT§!   •   ','§Y发放§!   •   ')[i]+v
            if c<6:p+=('    •    по ','    •    ','    •    数值 ')[i]+'§G[From.dtp_g_amt]§!'
            if c!=5:p+=('    •    срок в годах ','    •    years ','    •    年数 ')[i]+'§Y[From.dtp_g_y]§!'+('  (0 = бессрочно)','  (0 = permanent)','  (0 为永久)')[i]
            note.append(p)
        l['dtp_g_what'+str(c)]=tuple(note)
        control('what'+str(c),-668,106,866,39,'band',live+' '+fr(cat(c)))
        if c<5:
            l['dtp_g_undo'+str(c)]=tuple(a+v for a,v in zip(['§HАКТИВНЫЕ§!   •   Область действия — ','§HACTIVE§!   •   Applies to ','§H生效中§!   •   范围 '],who))
            control('undo'+str(c),-668,106,866,39,'band',active+' '+fr(cat(c)))
        control('detail'+str(c),-656,181,840,27,'label',pick+' '+fr(kind(7)+' '+cat(c)),bt='dtp_g_what'+str(c))
    control('grant',-668,192,201,34,'btn_go',here,187)
    control('active',-460,192,211,34,'btn_warn',here,188,allow=fr(managed))
    control('refresh',-242,192,153,34,'btn_key',here,189,allow=fr(managed))
    control('wipe',-82,192,280,34,'btn_danger',here,192,allow=fr(allrights))
    control('force',-668,234,100,32,'label',live+' '+fr(gv('cat',5,'<=')))
    for key in [1,4,5]:
        pot=live+' '+fr(cat(key) if key>1 else gv('cat',3,'<='))
        for j,num in enumerate(sets[key]):
            n='v'+str(key)+'_'+str(j)
            l['dtp_g_'+n]=(str(num),)*3
            control(n,-564+64*j,234,60,32,'btn_warn' if num<0 else 'btn_key',pot,200+key*10+j,'value_tt')
    control('read',79,234,119,32,'btn',live+' '+fr(gv('cat',5,'<=')),193,allow=fr(cv('dtp_amount',1,'>=')))
    timed=live+' '+fr(inv(cat(5)))
    control('time',-668,272,100,32,'label',timed)
    for j,num in enumerate(years):
        control('y'+str(j),-564+j*91,272,86 if j<7 else 125,32,'btn_key',timed,260+j,'years_tt')
    control('none',-668,309,866,28,'label',live+' '+fr(managed))
    control('stock_note',-668,272,866,54,'card',live+' '+fr(cat(5)))
    control('vanilla',-668,234,866,32,'card',live+' '+fr(cat(6)))
    control('show',-668,234,866,44,'card',active)
    control('info',-668,282,866,46,'label',active)
    control('capital_info',-668,234,866,32,'card',live+' '+fr(cat(7)))
    control('cap_warn',-668,309,866,28,'label',live+' '+fr(cat(7)))
    for r in rows:
        n='entry'+str(r.i)
        tag='name'+str(r.i)
        unit=(' (%)' if r.pct else '') if r.cat<4 else ''
        names=tuple(v+unit for v in r.names)
        if r.cat in (4,5):
            resource=r.key[8:] if r.cat==4 else r.key
            # Reuse an inline icon only when the shipped resources page references it.
            if resource in seenicons(m):names=tuple('£'+resource+'£  '+v for v in names)
        if r.cat<=4:l['dtp_g_'+tag]=names
        l['dtp_g_'+n]=tuple(w+('    §g•§!   §Y[From.'+counter(r.slot)+']§!'+q if r.cat<=4 else '') for w,q in zip(names,[' держ.',' empires',' 个帝国']))
        ok=OR(gv('mode',0),cv(counter(r.slot),0,'>')) if r.cat<=4 else gv('mode',0)
        tooltip='stock_tt' if r.cat==5 else 'native_tt' if r.cat==6 else 'cap_tt' if r.cat==7 else 'entry_tt'
        control(n,-668+(r.slot-1)%2*437,341+((r.slot-1)//2)*33,429,30,'btn',here+' '+fr(slot(r)),300+r.i,tooltip,fr(perm(r.cat)+' '+ok))
        control('purpose'+str(r.i),-656,154,840,27,'label',pick+' '+fr(item(r.i)),bt='dtp_g_'+(tag if r.cat<=4 else n))
    cap=here+' '+fr(cat(7))
    for j,(step,left) in enumerate(zip([-5,-1,1,5],[-668,-551,-30,87])):
        n='jump'+str(j)
        l['dtp_g_'+n]=(str(step) if step<0 else '+'+str(step),)*3
        control(n,left,676,111,30,'btn',cap,270+j,'page_tt',fr(gv('page',1-step,'>=')+' '+gv('page',19-step,'<=')))
    control('cap_num',-431,676,389,30,'label',cap)
    pages=anypage([1,2,6])
    control('prev',-668,676,192,30,'btn',here+' '+fr(pages),190,'page_tt',fr(gv('page',2)))
    control('next',6,676,192,30,'btn',here+' '+fr(pages),191,'page_tt',fr(gv('page',1)))
    l['dtp_g_num']=('Страница [From.dtp_g_page] / 2','Page [From.dtp_g_page] / 2','第 [From.dtp_g_page] / 2 页')
    control('num',-473,676,476,30,'label',here+' '+fr(pages))
    control('remove_note',-656,181,840,27,'label',pick+' '+fr(kind(8)))
    control('wipe_title',-656,154,840,27,'label',pick+' '+fr(kind(9)))
    control('wipe_note',-656,181,840,27,'label',pick+' '+fr(kind(9)))
    yes='dtp_g_allowed = yes '+fr(cv('dtp_b_total',0,'>'))
    control('execute',-410,657,608,44,'btn_go',pick+' '+fr(kind(7)),199,allow=yes)
    control('revoke',-410,657,608,44,'btn_danger',pick+' '+fr(kind(8,'>=')),199,allow=yes)
    for folder,s in [('scripted_effects','\n'.join(actions(rows)+route)),('scripted_triggers',triggers(rows)),('button_effects','\n\n'.join(b))]:
        assert s.count('{')==s.count('}'),folder
        save(m/'common'/folder/'dtp_gifts.txt','# DTP 12.7.0 | generated by tools/gifts70.py\n'+s+'\n')
    def layout(small,gui):
        out=journal_gui(gui)
        for k,x,y,w,h,sty,bt,tt,idle in geo:
            if small:y=56+round((y-56)*.86);h=round(h*.86)
            assert bt in l and (not tt or tt in l),(bt,tt)
            out.append(element(k,x,y,w,h,sty,bt,tt,passive=idle))
        return '\n'.join(out)
    return layout
from functools import lru_cache
@lru_cache(None)
def seenicons(m):
    return set(re.findall(r'£(\w+)£','\n'.join(rd(f)for f in (m/'localisation/english').glob('*.yml'))))

