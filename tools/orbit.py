#!/usr/bin/env python3
"""DTP 12.4.0 post-pass. Input: fresh 12.3 mod(s), after upgrade.py.
python3 orbit.py BASE [UIOD] [--compact]  (requires node + @napi-rs/canvas at build time).
python3 orbit.py BASE [UIOD] --shrink  (12.4.0 regular -> compact, once).
"""
import sys,re,subprocess
from pathlib import Path
mods=[Path(a) for a in sys.argv[1:] if not a.startswith('--')]
M=mods[0]
shrink='--shrink' in sys.argv
compact=shrink or '--compact' in sys.argv
def read(p):return p.read_text(encoding="utf-8")
def save(p,s):p.write_text(s,encoding="utf-8",newline="\n")
def sub1(s,a,b):
    if s.count(a)!=1:raise ValueError((str(a)[:84],s.count(a)))
    return s.replace(a,b)
def cut(s,a,b):
    i=s.index(a);j=s.index(b,i)
    return s[:i],s[i:j],s[j:]
def block(s):return re.findall(r'(?ms)^(\w+) = (\{.*?^\})',s)
T={}
def tr(k,ru,en,zh):T[k]=[ru,en,zh]
tr('dtp_o_select','Выбор A и B','Choose A / B','选择 A / B')
tr('dtp_o_manage','Управление','Government','帝国管理')
tr('dtp_o_close','×','×','×')
tr('dtp_o_close_tt','Закрыть панель и сбросить ожидание подтверждения. Выбранные цели и метки сохранятся.','Close the panel and cancel pending confirmations. Targets and marks are kept.','关闭面板并取消待确认的操作。保留所选目标和星系标记。')
tr('dtp_o_edit','§gРЕДАКТОРЫ§!','§gEDITORS§!','§g编辑器§!')
tr('dtp_o_empire','Держава и вид','Empire & species','帝国与物种')
tr('dtp_o_empire_tt','Открыть редактор державы A на последней вкладке. Здесь можно менять вид, правительство и черты.','Open empire A’s editor at the last tab used. Edit species, government and traits.','返回上次打开的帝国 A 编辑器页面，可修改物种、政体和特质。')
tr('dtp_o_world','Планета и система','Planet & system','行星与星系')
tr('dtp_o_world_tt','Открыть редактор планеты и её системы. Чтобы указать другую планету, выберите её в окне планеты.','Edit the target planet and its system. To set a different target, use the DTP strip in the planet view.','编辑目标行星及其所在星系。在行星界面的 DTP 工具栏中可更换目标。')
tr('dtp_o_fleet','Флот и армии','Fleet & armies','舰队与陆军')
tr('dtp_o_fleet_tt','Открыть конструктор флота и армий. Перед созданием проверьте владельца и место появления.','Open the fleet and army builder. Check the owner and spawn location before creating units.','打开舰队与陆军建造器。创建单位前，请核对所属帝国和生成位置。')
tr('dtp_o_leader','Лидеры','Leaders','领袖')
tr('dtp_o_leader_tt','Перейти к лидерам державы A. Выберите лидера для изменения уровня, возраста или черт.','Go to the leaders of A. Pick a leader to edit level, age or traits.','查看帝国 A 的领袖。选择一位领袖后，可修改等级、年龄或特质。')
tr('dtp_o_tech','Технологии','Technology','科技')
tr('dtp_o_tech_tt','Открыть каталог технологий державы A. Переход не выдаёт технологии.','Browse empire A’s technology catalogue. Opening the catalogue grants no technologies.','浏览帝国 A 的科技目录。仅打开目录不会授予科技。')
tr('dqoi186k','§g12.4.0§!','§g12.4.0§!','§g12.4.0§!')
tr('dq8i3rix','§YХОСТ§!','§YHOST§!','§Y房主§!')
tr('dql7arpb','§RПринудительный режим§!','§RForce mode on§!','§R强制模式已开启§!')
tr('dqe0et0z','§gЦели и быстрые действия§!','§gTargets and shortcuts§!','§g目标与快捷操作§!')
tr('dtp_u_home','§YБЫСТРЫЙ ДОСТУП§!','§YQUICK ACCESS§!','§Y快捷入口§!')
tr('dtp_u_fast','§YВЫДАТЬ ДЕРЖАВЕ A§!    Количество   §Y[From.dtp_amount]§!','§YGRANT TO A§!    Amount   §Y[From.dtp_amount]§!','§Y给予帝国 A§!    数量   §Y[From.dtp_amount]§!')
tr('dtp_u_recent','§YПОВТОРИТЬ§!    §gПолучатель — текущая держава A§!','§YREPEAT§!    §gApplies to the current empire A§!','§Y重复操作§!    §g将应用于当前选中的帝国 A§!')
tr('dqxdch7b','§gПосле выдачи ресурса здесь появится кнопка повтора.§!','§gGrant a resource to make the repeat button available here.§!','§g发放资源后，此处会显示重复操作按钮。§!')
tr('dqrx1g6e','Журнал действий','Activity log','操作日志')
tr('dqwn6gn5','Отмечено   [From.dtp_mcount]','Marks   [From.dtp_mcount]','已标记   [From.dtp_mcount]')
tr('dq3bpt6i','§RНет доступа.§! Запросите права у хоста в разделе «Доступ».','§RAccess denied.§! Ask the host for permissions in Access.','§R无权限。§!请在权限面板中向房主申请权限。')
tr('dqa66r16','§gAlt + цифра вводит число§!','§gAlt + digit enters a number§!','§g按 Alt + 数字键输入数值§!')
tr('dqbhu66e','Включить принудительный режим','Enable force mode','开启强制模式')
tr('dqkn4nru','Выключить принудительный режим','Disable force mode','关闭强制模式')
tr('dtp_q_hint','§G+§! Поставить   §Y−§! Снять    §gAlt+0–9§!', '§G+§! Mark   §Y−§! Unmark    §gAlt+0–9§!', '§G+§! 标记   §Y−§! 取消标记    §gAlt+0–9§!')
tr('dtp_o_show','Точки выкл.','Pins off','个人标记已关')
tr('dtp_o_hide','Точки вкл.','Pins on','个人标记已开')
tr('dtp_o_show_tt','Показать до 30 личных точек интереса в журнале. Общие метки систем и красные значки для всех игроков сохранятся.','Show up to 30 personal points of interest in the situation log. Shared marks and public red icons stay unchanged.','在情报日志中显示最多 30 个个人兴趣点。共享星系标记及所有玩家可见的红色图标均不受影响。')
tr('dtp_o_hide_tt','Скрыть личные точки интереса. Список отмеченных систем, красные значки и отметки других игроков сохранятся.','Hide personal points of interest. The marked list, public red icons and other players’ pins stay unchanged.','隐藏个人兴趣点。星系标记列表、公共红色图标和其他玩家的兴趣点均不受影响。')
def marks():
    p=M/'common/button_effects/dtp_orbit.txt'
    s=read(p)
    for k in ['hide','show']:
        flag='has_country_flag = dtp_poi_off'
        if k=='hide':flag='NOT = { '+flag+' }'
        effect='set_country_flag = dtp_poi_off\n                    dxi5lic = yes' if k=='hide' else '''remove_country_flag = dtp_poi_off
                    if = {
                        limit = {
                            OR = {
                                has_global_flag = dtp_q_dirty
                                AND = {
                                    check_variable = { which = dtp_mcount value > 0 }
                                    NOT = { exists = event_target:dtp_ml_1 }
                                }
                            }
                        }
                        dtp_q_sync = yes
                    }
                    else = { dxi5lic = yes }'''
        s+='''
dtp_o_'''+k+''' = {
    potential = { dtp_q_visible = yes from = { '''+flag+''' } }
    allow = { always = yes }
    effect = {
        hidden_effect = {
            if = {
                limit = { dtp_q_visible = yes }
                from = {
                    '''+effect+'''
                }
            }
        }
    }
}
'''
    s+='''
dtp_o_list = {
    potential = { from = { has_country_flag = dtp_open check_variable = { which = dtp_tab value = 15 } } }
    allow = { from = { dtp_q_access = yes } }
    effect = { hidden_effect = { dtp_q_send = { C = 4 } } }
}
'''
    save(p,s)
    # When points are turned off, avoid probing all 30 slots after every edit.
    # Retain the old cleanup path while a chain exists, even after losing rights.
    dir=M/'common/scripted_effects'
    core=next(f for f in dir.glob('dtp_scripted_effects*.txt') if '\ndxaa0zv = {' in read(f))
    s=read(core);b=dict(block(s))['dxaa0zv']
    u=sub1(b,'dxi5lic = yes','''if = {
                limit = { OR = { NOT = { has_country_flag = dtp_poi_off } has_event_chain = dtp_marks_chain } }
                dxi5lic = yes
            }''')
    save(core,sub1(s,b,u))
    # Do not evaluate every possible filter on every candidate. Test once per page,
    # then query that filter only. The order and the actual visit logic stay intact.
    p=dir/'dtp_quick_marks.txt'
    s=read(p);b=dict(block(s))['dtp_q_list']
    u=sub1(b,'''	else = {
	    every_system = {
	        limit = { dtp_q_match = yes }
	        dtp_q_visit = yes
	    }
	}''','''    else_if = {
        limit = { check_variable = { which = dtp_q_filter value = 2 } }
        every_system = { limit = { exists = owner owner = { is_same_value = root } } dtp_q_visit = yes }
    }
    else_if = {
        limit = { check_variable = { which = dtp_q_filter value = 3 } }
        if = {
            limit = { exists = event_target:dtp_q_empire }
            every_system = { limit = { exists = owner owner = { is_same_value = event_target:dtp_q_empire } } dtp_q_visit = yes }
        }
    }
    else_if = {
        limit = { check_variable = { which = dtp_q_filter value = 4 } }
        every_system = { limit = { NOT = { exists = owner } } dtp_q_visit = yes }
    }
    else_if = {
        limit = { check_variable = { which = dtp_q_filter value = 5 } }
        every_system = { dtp_q_visit = yes }
    }
    else_if = {
        limit = { check_variable = { which = dtp_q_filter value = 6 } }
        every_system = { limit = { has_star_flag = dtp_marked } dtp_q_visit = yes }
        set_variable = { which = dtp_mcount value = dtp_q_total }
        set_country_flag = dtp_u_counted
    }''')
    s=sub1(s,b,u)
    save(p,sub1(s,'\tdtp_q_count = yes\n\tdtp_q_refresh = yes','\tif = { limit = { NOT = { check_variable = { which = dtp_q_filter value = 6 } } } dtp_q_count = yes }\n\tdtp_q_refresh = yes'))
    # A missing result must never look like "denied", including in builds that
    # compare an unset variable to zero as true.
    p=next(f for f in M.glob('common/scripted_triggers/dtp_scripted_triggers*.txt') if '\ndz5t8qdg = {' in read(f))
    s=read(p);b=dict(block(s))['dz5t8qdg']
    assert 'dtp_last_ok' in b
    save(p,sub1(s,'dz5t8qdg = '+b,'dz5t8qdg = '+sub1(b,'from = {','from = {\n\t\tis_variable_set = dtp_last_ok')))
def marks_gui(s):
    k=next(t for t in s.splitlines() if 'name="dtp_q_hint"' in t)
    # The marks panel has its own moving parent, separate from the main panel.
    return sub1(s,k,'\n'.join([moved(k,-48,176,251,22),element('hide',209,175,135,24,'btn_on'),element('show',209,175,135,24,'btn')]))

tr('dtp_o_ed_close_tt','Закрыть редактор державы и отменить ожидающее подтверждение. Уже применённые изменения сохранятся.','Close the empire editor and cancel any pending confirmation. Applied changes are kept.','关闭帝国编辑器并取消待确认的操作。已生效的更改将保留。')
tr('dtp_o_pe_close_tt','Закрыть редактор планеты и отменить ожидающее подтверждение. Уже применённые изменения сохранятся.','Close the planet editor and cancel any pending confirmation. Applied changes are kept.','关闭行星编辑器并取消待确认的操作。已生效的更改将保留。')
def editor_exit():
    p=M/'events/dtp_events.txt';s=read(p)
    for name,count in [('ed',17),('pe',14)]:
        token='custom_gui = "dtp_'+name+'opt_close"\n\t\thidden_effect = {'
        assert s.count(token)==count,(name,s.count(token))
        s=s.replace(token,token.split('\n')[0]+'\n\t\tcustom_tooltip = dtp_o_'+name+'_close_tt\n\t\thidden_effect = {\n\t\t\tdtp_disarm = yes')
    save(p,s)

tr('dqz6jltu','ВЫБОР A И B','CHOOSE A / B','选择 A / B')
tr('dq7v83fg','УПРАВЛЕНИЕ','GOVERNMENT','帝国管理')
tr('dqfvx2ma','Выберите державу A и получателя B. Выбор сохраняется при переходе в другие разделы.','Choose empire A and recipient B. Both targets carry over to the other sections.','选择帝国 A 和接收方 B。切换页面后仍会保留所选目标。')
tr('dqevehid','Открыть выбор A и B. Сначала укажите державу A, затем получателя B.','Choose A / B. Set empire A first, then recipient B.','打开目标选择面板。先选择帝国 A，再选择接收方 B。')
tr('dq7m6g98','Управление державой A. Перед копированием проверьте обе цели в верхней строке.','Manage empire A. Check both targets above before copying.','管理帝国 A。复制前请核对上方的两个目标。')
tr('dqo6i9mp','Открыть управление державой A, её редактор, технологии и указы. Перед копированием проверьте B.','Manage empire A, open its editor and access technologies and edicts. Check B before copying.','管理帝国 A，打开编辑器并查看科技和法令。复制前请核对 B。')
tr('dqgwj1wv','Открыть «Управление». Здесь доступны редактор державы, технологии и указы.','Open Government for the empire editor, technologies and edicts.','打开帝国管理页面，使用帝国编辑器、科技和法令。')
tr('dtp_need_tc','Укажите державу A в разделе «Выбор A и B» или на полосе планеты либо флота.','Set empire A in Choose A / B, or use the planet or fleet strip.','在“选择 A / B”中设置帝国 A，也可使用行星或舰队工具栏。')
tr('dtp_need_rcp','Укажите получателя B в разделе «Выбор A и B» или на полосе планеты либо флота.','Set recipient B in Choose A / B, or use the planet or fleet strip.','在“选择 A / B”中指定接收方 B，也可使用行星或舰队工具栏。')
tr('dtp_need_force','Требуется принудительный режим. Переключатель находится на главной.','Force mode is required. The switch is on the main tab.','需要强制模式。可在主页切换。')
tr('dq14z3pj','Редактировать свою державу. Чтобы выбрать другую, откройте «Выбор A и B» или укажите её на полосе планеты либо флота.','Edit your empire. For a different empire, open Choose A / B or use the planet or fleet strip.','编辑自己的帝国。要改选其他帝国，请打开“选择 A / B”或使用行星或舰队工具栏。')
tr('dqnkxa1x','Передать лидера державе B. Укажите получателя в разделе «Выбор A и B».','Transfer this leader to B. Set the recipient in Choose A / B.','将领袖移交给帝国 B。在“选择 A / B”中指定接收方。')
tr('dqoz4ryl','Открыть все отмеченные системы на первой странице списка. Для снятия метки нажмите на имя. Требуется право на планеты и системы.','Open the first page of all marked systems. Click a name to unmark it. Requires planet and system permissions.','打开所有已标记星系的第一页。点击名称取消标记。需要行星与星系权限。')


def localize():
    for path in (M/'localisation').iterdir():
        lang=path.name;i={'russian':0,'simp_chinese':2}.get(lang,1)
        fresh={k:v[i] for k,v in T.items() if k.startswith('dtp_o_')}
        replaced=set()
        def transl(match):
            k=match[1]
            if k not in T:return match[0]
            assert k not in fresh
            replaced.add(k)
            return f' {k}:0 "{T[k][i]}"'
        for f in path.glob('*.yml'):
            if f.name.startswith('dtp_orbit_l_'): continue
            s=read(f);r=re.sub(r'(?m)^ (\w+):0 ".*"$',transl,s)
            if r!=s:save(f,r)
        assert set(T)==replaced|fresh.keys(),set(T)-replaced-fresh.keys()
        save(path/('dtp_orbit_l_'+lang+'.yml'),'\ufeffl_'+lang+':\n'+''.join(f' {k}:0 "{v}"\n' for k,v in fresh.items()))


ROUTES={'empire':('dq1fh2jj',296),'world':('dqnk8fcv',255),'fleet':('dqarljfg',268),'leader':('dq1fh2jj',296),'tech':('dqvudoro',371)}
def buttons():
    dir=M/'common/button_effects'
    files=sorted(dir.glob('dtp_buttons*.txt'))
    defs={k:v for f in files for k,v in block(read(f))}
    # Use exactly the old event dispatcher, permission checks, active player and scopes.
    reset='dtp_disarm = yes\n\t\t\tfrom = { remove_country_flag = dtp_q_open }'
    toggle=defs['dq5sot7q']
    edited=sub1(toggle,'hidden_effect = {','hidden_effect = {\n\t\t\t'+reset)
    opened='from = { has_country_flag = dtp_open }'
    home='from = { has_country_flag = dtp_open check_variable = { which = dtp_tab value = 15 } }'
    result='# DTP 12.4.0 • panel actions\n'+'''dtp_o_close = {
    potential = { from = { has_country_flag = dtp_open } }
    allow = { always = yes }
    effect = {
        hidden_effect = {
            dtp_disarm = yes
            from = {
                remove_country_flag = dtp_q_open
                remove_country_flag = dtp_open
                dtp_vsync = yes
            }
        }
    }
}
'''
    for name,(k,num) in ROUTES.items():
        pot=home if name in ('leader','tech') else opened
        base=defs[k]
        assert f'which = dtp_act value = {num} ' in ' '.join(base.split())
        assert 'allow = { always = yes }' in ' '.join(base.split())
        head,body=base.split('allow =',1)
        body=sub1(body,'dyszsbn5 = yes','dyth6y12 = yes') # dispatch disarms pending actions
        if name=='leader':
            body=sub1(body,'set_variable = {','''set_variable = { which = dtp_edtab value = 11 }
                set_variable = { which = dtp_edcat value = 1 }
                set_variable = { which = dtp_edpg value = 1 }
                set_variable = {''')
        result+='dtp_o_'+name+' = {\n\tpotential = { '+pot+' }\n\tallow ='+body+'\n'
    edits={'dq5sot7q':edited}
    # Apply the same disarm path to the four original entry points.
    for k,num in ROUTES.values():edits[k]=sub1(defs[k],'dyszsbn5 = yes','dyth6y12 = yes')
    seen=set()
    for f in files:
        s=read(f);r=s
        for k,b in edits.items():
            token=k+' = '+defs[k]
            if token in s:
                r=sub1(r,token,k+' = '+b)
                seen.add(k)
        if r!=s:save(f,r)
    assert seen==edits.keys()
    save(dir/'dtp_orbit.txt',result)
def targets():
    # Use both cards for tab 8. Only change the three conditions shared by the card
    # buttons. This includes the empty target fallbacks for all sixteen player slots.
    changed=[]
    for f in M.glob('common/scripted_triggers/dtp_scripted_triggers*.txt'):
        s=read(f);r=s
        for k,b in block(s):
            tabs=re.findall(r'which = dtp_tab value = (\d+)',' '.join(b.split()))
            if tabs not in [['8','11','12'],['2','16','7'],['2','7','1','5','6','16']]:continue
            assert k.startswith('dz')
            if tabs[0]=='8':
                new,n=re.subn(r'\s*check_variable\s*=\s*\{\s*which = dtp_tab\s+value = 8\s*\}', '',b)
            else:
                new,n=re.subn(r'(OR = \{)(?=\s*check_variable = \{\s*which = dtp_tab)',r'\1'+'\n\t\t\tcheck_variable = { which = dtp_tab value = 8 }',b)
            assert n==1,k
            r=sub1(r,k+' = '+b,k+' = '+new);changed.append(k)
        if r!=s:save(f,r)
    assert len(changed)==68,len(changed)
def element(k,x,y,w,h,style,active=None,left=False):
    key='dtp_o_'+k
    tip='' if active else ' tooltipText="'+key+'_tt" clicksound=interface'
    return ('effectbuttonType={name="%s" position={x=%s y=%s} size={x=%s y=%s} quadTextureSprite="GFX_dtp_%s" font="cg_16b" buttonText="%s" effect="%s"%s%s}'%
         (key,x,y,w,h,style,key,active or key,tip,' format=left' if left else ''))
def first(s):return re.search(r'name="(\w+)"',s)[1]
def rect(s):return list(map(int,re.findall(r'[xy]=(-?\d+)',s)[:4]))
def moved(s,x,y,w,h):
    return re.sub(r'position=\{x=-?\d+ y=-?\d+\} size=\{x=\d+ y=\d+\}',f'position={{x={x} y={y}}} size={{x={w} y={h}}}',s)
def home(s):
    # Shared blank area, below the side tabs, is outside the results and warning rows.
    extra=[
      element('close',156,66,40,32,'btn_key'),element('edit',-868,632,170,18,'label','dqsy9yxc',True),
      element('empire',-878,652,196,32,'ib_win_chip'),
      element('world',-878,688,196,32,'ib_n_planet'),
      element('fleet',-878,724,196,32,'ib_n_fleet'),
      element('leader',-58,644,124,36,'btn_win'),
      element('tech',72,644,126,36,'btn_win')]
    pos={}
    for ids,y,h in [
      ('dqug8hhu',226,142),('dqppdlyz',236,18),('dq6mzjbd',261,2),('dqs572ux',233,24),
      ('dq311tq5 dqs8r5hk dqy4rqya',268,44),('dq7mi2ph dqrdfjbl dq6yh55a',318,44),
      ('dqwvbiug',372,106),('dqiujcn5',379,18),('dq06g9pv',401,2),('dq53v1db',376,24),
      ('dqt7oyqe dqkhs1aw dqo7c4i0',406,32),('dqajw2nc dqkn2xll dqazrde6',442,32),
      ('dq1p3e7b',482,112),('dqefr4um',489,18),('dqvau94s',511,2),('dqr707xc',486,24),
      ('dqxdch7b',516,32),('dqrx1g6e dqwn6gn5 dqmejjg3',554,34),
      ('dq5snuie',598,68),('dqaeapjz',605,18),('dqq9vcj1',625,2),('dq5tzsfq',602,24),
      ('dqbhu66e dqkn4nru',630,32),('dq3bpt6i',668,20)]:
        for i in ids.split():pos[i]=(y,h)
    repeats=0;out=[]
    for line in s.splitlines():
        if 'effectbuttonType={' in line:
            k=first(line);x,y,w,h=rect(line)
            if k in pos:y,h=pos.pop(k)
            if x==-668 and y==484 and 'GFX_dtp_ib_go_repeat"' in line:
                repeats+=1;y=516;h=32
            if k in ('dqqzxy2t','dq9hgti1'):line=sub1(line,'buttonText="dq7mi2ph"','buttonText="dtp_o_select"')
            if k in ('dq31bt7l','dqi3l4xz'):line=sub1(line,'buttonText="dq31bt7l"','buttonText="dtp_o_manage"')
            if k=='dq7mi2ph':line=sub1(line,'buttonText="dq7mi2ph"','buttonText="dtp_o_manage"')
            if k=='dqxdch7b':x+=10;w-=10
            if k=='dqwn6gn5':line=sub1(line,'effect="dqrdfjbl"','effect="dtp_o_list"')
            if k=='dtp_u_home_marks':line=line.replace('GFX_dtp_btn_go','GFX_dtp_ib_go_map')
            if k=='dq8c2e6w':x=-46
            if k=='dql7arpb':x=-178;w=205
            if k=='dqoi186k':x=-568
            if k=='dq180scz':w=260
            if k=='dqe0et0z':x=-400;w=256
            line=moved(line,x,y,w,h)
        out.append(line)
    assert not pos and repeats==51,(pos,repeats)
    return '\n'.join(out+extra)


def squash(s,fn):
    def fit(match):
        z=match[0];x,y,w,h=rect(z)
        v=fn(y);q=max(1,fn(y+h)-v)
        if w==h and w>=14 and ('alwaysTransparent=yes' in z or '"GFX_dtp_ico' in z or 'GFX_dtp_badge' in z or 'GFX_dtp_logo' in z):
            x+=(w-q)//2;w=q
        return moved(z,x,v,w,q)
    return re.sub(r'effectbuttonType=\{[^\n]+',fit,s)
def main(f):
    s=read(f)
    if not shrink:
        a,b,c=cut(s,'# Main toolpack','\n}\n# DTP 12.3 independent marks panel')
        s=a+home(b)+marks_gui(c)
        # The right attachment point includes the 210px handle. At 1280px this
        # leaves 20px clear at the left edge. Keep both anchors in alignment.
        for x in (-360,-690):
            s,n=re.subn(r'position = \{ x = '+str(x)+r' y = (40|50) \}',lambda m:'position = { x = '+str(x+200)+' y = '+m[1]+' }',s)
            assert n==1,(n,f)
    if compact:
        a,b,c=cut(s,'# Main toolpack','\n}\n# DTP 12.3 independent marks panel')
        s=a+squash(b,lambda y:56+round((y-56)*.86))+c
        for x in (-160,-490):
            s,n=re.subn(r'position = \{ x = '+str(x)+r' y = (40|50) \}',lambda m:'position = { x = '+str(x)+' y = 36 }',s)
            assert n==1,(n,f)
    save(f,s)
def editor(f,pe):
    s=read(f)
    n=14 if pe else 17
    if not shrink:
        # Old event buttons were still drawn over the movable grip added in 12.3.
        s,removed=re.subn(r'(?m)^[ \t]*effectbuttonType=\{name="(?:dq8zseua|dqktnbyi)" position=\{x=0 y=0\}[^\n]*buttonText="dq8zseua"[^\n]*\n','',s)
        assert removed==n
        assert s.count('width = 1120 height = 700')==n
        s=s.replace('width = 1120 height = 700','width = 1120 height = 850')
    if compact:
        for original,replacement,count in [
          ('width = 1120 height = 850','width = 1120 height = 700',n),
          ('width = 320 height = 30','width = 320 height = 25',n),
          ('x = 320 y = 30 } quadTextureSprite = "GFX_dtp_btn_key"','x = 320 y = 25 } quadTextureSprite = "GFX_dtp_btn_key"',n),
          ('x = 14 y = 126 }','x = 14 y = 104 }',n),
          ('x = 194 y = %d }'%(604 if pe else 580),'x = 194 y = %d }'%(495 if pe else 476),n),
          ('width = 194 height = %d }'%(40 if pe else 32),'width = 194 height = %d }'%(32 if pe else 26),2*n+1),
          ('x = 194 y = %d }'%(36 if pe else 29),'x = 194 y = %d }'%(30 if pe else 24),2*n+1),
          ('x = 9 y = %d } size = { x = 20 y = 20 }'%(8 if pe else 4),'x = 9 y = %d } size = { x = 20 y = 20 }'%(5 if pe else 2),2*n)]:
            assert s.count(original)==count,(original,count,s.count(original))
            s=s.replace(original,replacement)
        s=squash(s,lambda y:round(y*700/850))
    save(f,s)
def base():
    if not shrink:
        buttons();targets();localize();marks();editor_exit()
        if '--no-art' not in sys.argv:
            subprocess.run(['node',Path(__file__).with_name('orbit_skin.cjs'),M],check=True)
    for pe,f in enumerate(['dtp_editor_windows.gui','dtp_planet_windows.gui']):editor(M/'interface'/f,pe)
if (M/'interface/dtp_editor_windows.gui').exists():base()
for mod in mods:
    main(mod/'interface/dtp_planet_editor.gui')
    for f in [mod/'descriptor.mod',mod.parent/(mod.name+'.mod'),mod/'README.txt']:
        if f.exists() and not shrink:save(f,read(f).replace('12.3.0','12.4.0'))
print('DTP 12.4.0', 'Compact' if compact else 'Standard',*mods)

