"""DTP 12.5.0. Slot allocation, destructive confirmations and map actions.
Imported by groups.py, applied to all GUI variants."""
from pathlib import Path
import re
from recipients import rd,save,sub1,block,cv,sv,element,langidx,write_strings,fr,AND,nt,ex,at,clear,cmd,send,comp,condlist,OPS,tab,perm
def alloc(m):
    # First-use seat allocation. Count+1 collides if e.g. #2 has disappeared
    # and #3 still exists. Do not assign #16 twice on overflow.
    p=m/'common/scripted_effects/dtp_scripted_effects.txt';s=rd(p)
    old=block(s,'dxxohrp')
    a=old.index('set_country_flag = dtp_pidx_self')
    b=old.index(sv('dtp_amount',1000))
    seats=range(1,17)
    seq=lambda xs:'\n        '.join(('if' if j==0 else 'else_if')+' = { limit = { '+a+' } '+b+' }' for j,(a,b) in enumerate(xs))
    used=lambda i:'dtp_v_used_'+str(i)
    busy=lambda i:'has_country_flag = '+used(i)
    # Probe assigned country slots once per old save, then only when allocating.
    scan=seq([(cv('dtp_pidx',n),'prev = { set_country_flag = '+used(n)+' }')for n in seats])
    bad=condlist([cv('dtp_pidx',1,'<'),cv('dtp_pidx',16,'>')]+[AND(cv('dtp_pidx',n)+' '+busy(n)) for n in seats])
    unused=seq([(nt(busy(n)),sv('dtp_pidx',n)+' dtp_v_new_seat = { N = '+str(n)+' }')for n in seats])
    release='\n        '.join(comp(busy(n),'remove_country_flag = '+used(n)) for n in seats)
    first=old[:a]+sv('dtp_pidx',0)+'\n        '+old[b:]
    first=first.rsplit('}',1)[0]+'''
    if = {
        limit = { NOT = { has_country_flag = dtp_v_registered } }
        every_country = {
            limit = { is_variable_set = dtp_pidx NOT = { is_same_value = prev } }
            '''+scan+'''
        }
        if = {
            limit = { '''+bad+''' }
            '''+unused+'''
            else = { set_variable = { which = dtp_pidx value = 0 } }
        }
        '''+release+'''
        if = {
            limit = { check_variable = { which = dtp_pidx value > 0 } }
            set_country_flag = dtp_v_registered
            remove_country_flag = dtp_v_blocked
        }
        else = {
            set_country_flag = dtp_v_blocked
            remove_country_flag = dtp_open
            remove_country_flag = dtp_q_open
            remove_country_flag = dtp_ed_open
            remove_country_flag = dtp_pe_open
            set_variable = { which = dtp_act value = -1 }
            set_variable = { which = dtp_q_cmd value = 0 }
            set_variable = { which = dtp_u_cmd value = 0 }
        }
    }
}'''
    names=['dtp_'+n+'_$N$' for n in 'tc rcp tf tp tsp esl hl2 c_owner u_a u_fa u_fb u_fu q_back'.split()]
    names+=['dtp_q_$N$_'+str(r)for r in range(10)]
    fresh='dtp_v_new_seat = {\n    optimize_memory\n    '+'\n    '.join(clear(n)for n in names)+'''
    every_country = {
        limit = { OR = { has_country_flag = dtp_v_pick_$N$ has_country_flag = dtp_v_bank1_$N$ has_country_flag = dtp_v_bank2_$N$ } }
        remove_country_flag = dtp_v_pick_$N$
        remove_country_flag = dtp_v_bank1_$N$
        remove_country_flag = dtp_v_bank2_$N$
    }
    remove_country_flag = dtp_v_has1
    remove_country_flag = dtp_v_has2
    remove_country_flag = dtp_u_saved
    remove_country_flag = dtp_q_undo
    remove_country_flag = dtp_ok_tc
    remove_country_flag = dtp_ok_rcp
    remove_country_flag = dtp_ok_tp
    remove_country_flag = dtp_ok_tf
}'''
    save(p,sub1(s,old,first+'\n\n'+fresh))
    f=next(p for p in (m/'common/button_effects').glob('dtp_buttons_*.txt') if 'dq5sot7q = {' in rd(p))
    s=rd(f);old=block(s,'dq5sot7q')
    new=sub1(old,'else = {','else_if = { limit = { NOT = { has_country_flag = dtp_v_blocked } }')
    save(f,sub1(s,old,new))
def monthly(m):
    f=m/'events/dtp_catalog_events.txt';s=rd(f);e=s.index('id = dtp.1207')
    a=s.index('\t\tevery_country = {\n\t\t\tlimit = {\n\t\t\t\thas_country_flag = dtp_gm_role',e)
    b=s.index('\t\tif = {\n\t\t\tlimit = {\n\t\t\t\tNOT = { has_global_flag = dtp_host_set }',a)
    orig=s[a:b]
    assert orig.count('every_owned_fleet')==2 and orig.count('\n\t\tevery_country')==5
    # Collapse six outer loops to one and two fleet lists into one. Keep
    # monthly semantics for all old mark fleets, permissions and war rules.
    save(f,s[:a]+'''        every_country = {
            if = {
                limit = { has_country_flag = dtp_gm_role }
                every_country = {
                    limit = { has_closed_borders = prev }
                    set_closed_borders = { who = prev status = no }
                }
            }
            if = {
                limit = { has_country_flag = dtp_claimmark }
                remove_country_flag = dtp_claimmark
                remove_modifier = dtp_claimfree
            }
            if = {
                limit = { is_ai = no }
                every_owned_fleet = {
                    limit = { OR = { has_fleet_flag = dtp_beacon has_fleet_flag = dtp_marker } }
                    if = { limit = { has_fleet_flag = dtp_beacon } delete_fleet = this }
                    else_if = {
                        limit = { NOT = { has_fleet_flag = dtp_mk_alive } }
                        fleet_event = { id = dtp.1281 }
                        every_owned_ship = { add_modifier = { modifier = dtp_marker_ship days = -1 } }
                    }
                }
            }
            if = {
                limit = { has_country_flag = dtp_open NOT = { dxvgich = yes } NOT = { has_country_flag = dtp_host_seat } NOT = { count_country = { limit = { is_ai = no } count = 1 } } }
                remove_country_flag = dtp_open
            }
            if = {
                limit = { has_country_flag = dtp_ed_open NOT = { dxvgich = yes } }
                remove_country_flag = dtp_ed_open
            }
            if = {
                limit = { has_country_flag = dtp_b_wait OR = { is_ai = yes NOT = { has_country_flag = dtp_open } } }
                dtp_b_leave = yes
            }
        }
'''+s[b:])
def guard(m):
    p=m/'events/dtp_dispatch_01.txt';s=rd(p)
    marker='if = { limit = { from = { check_variable = { which = dtp_dis value = 1 } } } dtp_disarm = yes }'
    conditions=tab(1)+' '+perm('planet')+' '+fr(cv('dtp_mcount',0,'>')+' has_country_flag = dtp_u_counted')+' NOT = { has_global_flag = dtp_q_dirty } '+ex('dtp_ml_1')+' '+at('dtp_ml_1','has_star_flag = dtp_marked')
    guards=[]
    for arm,confirm,tag,rc in [(73,75,'tr',7),(74,77,'free',32),(88,89,'free2',32)]:
        k='dtp_arm_m_'+tag
        stage='set_country_flag = '+k
        pre=conditions
        if arm==73:pre+=' '+ex('dtp_r')
        new=comp(pre,(comp(ex('dtp_v_signer'),at('dtp_v_signer','remove_country_flag = dtp_arm_m_tr'))+' ' if arm==73 else '')+stage+(' '+at('dtp_r','save_global_event_target_as = dtp_v_to')+' save_global_event_target_as = dtp_v_signer' if arm==73 else ''))+' else = { '+sv('dtp_rc',rc)+' '+sv('dtp_rr',2)+' }'
        s=sub1(s,'hidden_effect = { from = { '+stage+' } }','hidden_effect = { from = { '+new+' } }')
        case=pre+' '+fr('has_country_flag = '+k)
        if arm==73:case+=' '+ex('dtp_v_signer')+' '+fr('is_same_value = event_target:dtp_v_signer')+' '+ex('dtp_v_to')+' '+at('dtp_r','is_same_value = event_target:dtp_v_to')
        guards.append(comp(fr(cv('dtp_act',confirm))+' NOT = { AND = { '+case+' } }',fr(sv('dtp_act',-1)+' '+sv('dtp_rc',rc)+' '+sv('dtp_rr',2))))
    s=s.replace(marker,'\n        '.join(guards)+'\n        '+marker,1)
    save(p,s)
    f=m/'common/scripted_effects/dtp_scripted_effects.txt';s=rd(f)
    old=block(s,'dtp_disarm')
    extra='\n        '.join([comp(ex('dtp_v_signer')+' is_same_value = event_target:dtp_v_signer',clear('dtp_v_to')+' '+clear('dtp_v_signer')),comp(ex('dtp_v_lock')+' is_same_value = event_target:dtp_v_lock',clear('dtp_v_a')+' '+clear('dtp_v_b')+' '+clear('dtp_v_lock')),'remove_country_flag = dtp_v_link','remove_country_flag = dtp_v_cut'])
    s=sub1(s,old,sub1(old,'remove_country_flag = dtp_arm_m_tr',extra+'\n        remove_country_flag = dtp_arm_m_tr'))
    s=s.replace('remove_country_flag = dtp_u_gclear remove_country_flag = dtp_arm_m_tr','remove_country_flag = dtp_u_gclear remove_country_flag = dtp_v_link remove_country_flag = dtp_v_cut remove_country_flag = dtp_arm_m_tr')
    save(f,s)
def lanes(m,T,buttons):
    from groups import button,ev,cfg,choose,flag,setf,drop
    pair=tab(1)+' '+fr(nt(cv('dtp_spage',1))+' '+cv('dtp_mcount',2)+' has_country_flag = dtp_u_counted')+' NOT = { has_global_flag = dtp_q_dirty } '+ex('dtp_ml_1')+' '+ex('dtp_ml_2')+' '+nt(ex('dtp_ml_3'))+' '+at('dtp_ml_1','has_star_flag = dtp_marked NOT = { is_same_value = event_target:dtp_ml_2 }')+' '+at('dtp_ml_2','has_star_flag = dtp_marked')
    T.extend([cfg('pair',pair),cfg('linked',at('dtp_ml_1','has_hyperlane_to = event_target:dtp_ml_2')),
              cfg('match',ex('dtp_v_lock')+' '+fr('is_same_value = event_target:dtp_v_lock')+' '+ex('dtp_v_a')+' '+ex('dtp_v_b')+' '+at('dtp_ml_1','is_same_value = event_target:dtp_v_a')+' '+at('dtp_ml_2','is_same_value = event_target:dtp_v_b'))])
    p=m/'events/dtp_workshop.txt';s=rd(p)
    s=s.replace(cmd(103),cmd(103)+' '+cmd(153)+' '+cmd(154),1)
    rules=[];waiting=[]
    for j,k in enumerate(['link','cut']):
        state=(ev('linked') if j else nt(ev('linked')))
        base=ev('pair')+' '+state
        guard=base+' '+perm('planet')
        ready=ev('match')+' '+fr(flag(k))
        waiting.append(AND(ready+' '+state))
        apply='go_'+k
        buttons.extend([button(k,base+' '+nt(AND(ready)),perm('planet'),151+j),button(apply,base+' '+ready,perm('planet'),153+j)])
        snap=fr('save_global_event_target_as = dtp_v_lock '+setf(k))+' '+at('dtp_ml_1','save_global_event_target_as = dtp_v_a')+' '+at('dtp_ml_2','save_global_event_target_as = dtp_v_b')
        rules.append((cmd(151+j)+' '+guard,snap))
        act=('remove' if j else 'add')+'_hyperlane = { from = event_target:dtp_ml_1 to = event_target:dtp_ml_2 }'
        # Only report success if the connection actually changed.
        result=fr(sv('dtp_rc',77)+' '+sv('dtp_rr',2))+' '+comp(nt(AND(state)),fr(sv('dtp_rr',1)))
        rules.append((cmd(153+j),choose([(guard+' '+ready,act+' '+result)],fr(sv('dtp_rc',77)+' '+sv('dtp_rr',2)))+' dtp_disarm = yes'))
    buttons.append(button('pair_title',ev('pair')))
    buttons.append(button('lane_cancel',ev('pair')+' '+condlist(waiting),act=155))
    buttons.append(button('lane_tip',ev('pair')+' '+nt(condlist(waiting))))
    anchor='\n\t\telse_if = {\n\t\t\tlimit = { '+cmd(28)+' }'
    q='\n        else_if = { limit = { '+cv('dtp_u_cmd',151,'>=')+' '+cv('dtp_u_cmd',155,'<=')+' }\n            '+choose(rules)+'\n        }'
    save(p,sub1(s,anchor,q+anchor))
def linegui(mod):
    f=mod/'interface/dtp_planet_editor.gui';s=rd(f)
    small='name="dtp_b_head" position={x=-668 y=106}' not in s
    def y(z):return 56+round((z-56)*.86) if small else z
    out=[]
    for k,x,z,w,h,style,passive in [('pair_title',-668,273,866,37,'card',True),('lane_tip',-668,318,566,39,'label',True),
         ('link',-94,318,292,39,'btn_go',False),('cut',-94,318,292,39,'btn_warn',False),
         ('go_link',-668,318,566,39,'btn_go',False),('go_cut',-668,318,566,39,'btn_danger',False),('lane_cancel',-94,318,292,39,'btn',False)]:
        n='dtp_v_'+k
        out.append(element(n,x,y(z),w,y(z+h)-y(z),style,n,'' if passive else n+'_tt',n,passive))
    anchor=next(l for l in s.splitlines()if 'name="dtp_b_cancel"' in l)
    save(f,sub1(s,anchor,anchor+'\n'+'\n'.join(out)))
def apply(mods,T,buttons):
    m=mods[0]
    alloc(m);monthly(m);guard(m);lanes(m,T,buttons)
    guidance(m)
    copy_edits(m);collapse(m)
    for mod in mods:linegui(mod)
    loc={}
    def add(k,*v):loc['dtp_v_'+k]=v
    add('pair_title','§YГИПЕРЛИНИЯ§!    [dtp_ml_1.GetName]    •    [dtp_ml_2.GetName]','§YHYPERLANE§!    [dtp_ml_1.GetName]    •    [dtp_ml_2.GetName]','§Y超空间航道§!    [dtp_ml_1.GetName]    •    [dtp_ml_2.GetName]')
    add('lane_tip','Для быстрой правки оставьте ровно две метки.','Keep exactly two systems marked for a quick edit.','只标记两个星系即可快速编辑。')
    add('link','Соединить…','Connect…','连接…')
    add('cut','Разъединить…','Disconnect…','断开…')
    add('go_link','Провести гиперлинию','Create hyperlane','创建超空间航道')
    add('go_cut','Удалить прямую гиперлинию','Remove direct hyperlane','移除直连超空间航道')
    add('lane_cancel','Отмена','Cancel','取消')
    add('lane_cancel_tt','Снять подтверждение. Обе метки сохранятся.','Cancel this change. Both marks are kept.','取消操作，保留两个标记。')
    for k in ('link','cut'):
        add(k+'_tt','Показать подтверждение для двух отмеченных систем. Требуется право на изменение систем.','Preview the change for these two systems. Requires system editing rights.','预览对两个已标记星系的变更。需要星系编辑权限。')
    add('go_link_tt','Создать прямой путь между [dtp_ml_1.GetName] и [dtp_ml_2.GetName]. Метки останутся.','Connect [dtp_ml_1.GetName] and [dtp_ml_2.GetName] directly. Both marks are kept.','直接连接 [dtp_ml_1.GetName] 和 [dtp_ml_2.GetName]，保留标记。')
    add('go_cut_tt','Удалить путь между [dtp_ml_1.GetName] и [dtp_ml_2.GetName]. Система может оказаться отрезанной.','Remove the route between [dtp_ml_1.GetName] and [dtp_ml_2.GetName]. This can isolate a system.','移除 [dtp_ml_1.GetName] 和 [dtp_ml_2.GetName] 之间的直连航道，可能导致星系被孤立。')
    write_strings(m,'dtp_groups',loc)
def guidance(m):
    # A noninteractive guide occupies the otherwise empty strip. Keep the
    # actual drag handle short so it can still move outside the parent.
    data={
    'ed':[
    ('Этика и форма правления изменятся у державы A. Сначала проверьте её имя.','Ethics and government affect empire A. Check its name first.','思潮和政体将作用于帝国 A，请先核对名称。'),
    ('Проверьте державу A и совместимость модели с её правлением.','Check A and whether the civic fits its authority.','请核对帝国 A 及其权力制度是否与该国民理念兼容。'),
    ('Здесь традиции выдаются целой веткой. Проверьте державу A.','Traditions apply to A as a complete tree. Check the empire first.','此处会为 A 添加整棵传统树，请先确认目标。'),
    ('Перед удалением бонуса возвышения проверьте выбор A и связанные с ним эффекты.','Check A and dependent effects before removing an ascension perk.','移除飞升天赋前，请检查 A 和相关效果。'),
    ('Для изменения политики A выберите вариант в нужной категории.','Pick the category, then choose the policy option for A.','先选择政策类别，再为 A 指定该类别的政策选项。'),
    ('Черта применяется к выбранному виду. Проверьте название вида и державы.','Traits affect the selected species. Check both the species and empire.','特质作用于所选物种，请核对物种和帝国。'),
    ('Права действуют для выбранного вида в державе A.','Rights apply to the selected species in empire A.','物种权利仅在帝国 A 内对所选物种生效。'),
    ('Проверьте державу A перед сменой названия, флага или облика.','Check A before changing the name, flag or appearance.','更改名称、旗帜或外观前，请核对帝国 A。'),
    ('Бонус получает только A. Для планеты и флота выберите объект в модификаторах.','Only A receives empire bonuses. Pick planets or fleets in Modifiers.','帝国加成仅给予 A。行星和舰队请在修正面板选择。'),
    ('Сначала выберите класс портрета. Проверьте вид, который получит новый облик.','Select a portrait class first. Check which species will change.','先选择肖像类别，再核对要更改外观的物种。'),
    ('Проверьте имя лидера перед изменением уровня, возраста или черт.','Check the leader’s name before changing level, age or traits.','修改等级、年龄或特质前，请先确认领袖姓名。'),
    ('Для одной технологии нажмите на её название. Проверьте A перед массовой выдачей.','Choose an individual technology by name. Check A before a bulk grant.','按名称选择单项科技。批量授予前请检查 A。'),
    ('Указы включаются для державы A. Проверьте состояние указа перед нажатием.','Edicts affect empire A. Check the current state before clicking.','法令作用于帝国 A，请先检查当前状态。'),
    ('Держава A и выбранный флот могут иметь разных владельцев. Проверьте цель.','The selected fleet can belong to another empire. Check the target.','所选舰队可能不属于帝国 A。请先核对目标。'),
    ('Проверьте державу A перед сменой идеологии или её силы.','Check A before changing ideology or its strength.','更改意识形态或其强度前，请核对 A。'),
    ('Резолюции могут затронуть других членов Галактического сообщества.','Resolutions can affect other members of the Galactic Community.','议案可能影响银河共同体的其他成员。'),
    ('Зелёная рамка означает, что предмет есть у A. Золотая указывает на выбор для удаления.','Green means A owns the item. Gold marks a pending removal.','绿色表示 A 已拥有该物品，金色表示等待移除。')],
    'pe':[
    ('Проверьте имя планеты перед сменой класса. Условия для колонии могут измениться.','Check the planet before changing its class. Colony conditions may change.','更改星球类别前请核对星球，殖民条件可能发生变化。'),
    ('Проверьте размер планеты и её владельца перед изменением колонии.','Check size and owner before editing the colony.','编辑殖民地前请核对星球大小和所有者。'),
    ('Действия со звездой затрагивают систему выбранной планеты.','Star actions affect the selected planet’s system.','恒星操作作用于所选行星所在的星系。'),
    ('Залежи и препятствия меняются на выбранной планете. Проверьте её имя.','Deposits and blockers apply to the selected planet. Check its name.','资源储藏和障碍作用于所选星球，请检查名称。'),
    ('Проверьте планету и тип района перед добавлением или удалением.','Check the planet and district type before adding or removing districts.','增减区划前请确认行星和区划类型。'),
    ('Сначала проверьте район, в котором будет изменена зона.','Check which district will receive the zone first.','请先确认要修改特区的区划。'),
    ('Перед сносом здания проверьте колонию и название постройки.','Check the colony and building name before demolition.','拆除建筑前请核对殖民地和建筑名称。'),
    ('Проверьте выбранный объект перед размещением аномалии или места раскопок.','Check the selected object before placing an anomaly or archaeology site.','放置异常现象或考古遗址前，请确认目标天体。'),
    ('Специализация меняет назначение выбранной колонии.','The designation changes the role of the selected colony.','殖民地规划将改变所选殖民地的职能。'),
    ('Проверьте планету, на которой изменятся природные особенности.','Check the planet whose natural features will change.','请确认要修改自然特征的星球。'),
    ('Проверьте вид и колонию перед изменением численности населения.','Verify the species and colony before changing population.','更改人口数量前请确认物种和殖民地。'),
    ('Модификатор получит выбранная планета. Владелец указан вверху.','The selected planet receives the modifier. Its owner is shown above.','修正将作用于所选行星。请核对上方的所有者。'),
    ('Быстрый способ соединить две системы — отметить обе и открыть «Системы».','For a quick hyperlane, mark both systems and open Systems.','快速创建航道时，先标记两个星系，再打开星系面板。'),
    ('Опасные объекты могут повлиять на соседние системы. Проверьте место появления.','Threats may affect nearby systems. Check the spawn location.','威胁可能波及邻近星系。请先核对生成位置。')]}
    loc={}
    for tag,name in [('pe','planet'),('ed','editor')]:
        p=m/'interface'/('dtp_'+name+'_windows.gui');s=rd(p)
        pattern=r'(?s)(name = "dtp_'+tag+r'_win_(\d+)".*?buttonType = \{ name = "dtp_grab" [^\n]*)'
        def replace(q):
            n=int(q[2]);k='dtp_v_guide_'+tag+str(n);loc[k]=data[tag][n-1]
            height=re.search(r'size = \{ x = 320 y = (\d+) \}',q[1])[1]
            return q[1]+'\n            buttonType = { name = "dtp_v_guide" position = { x = 324 y = 0 } size = { x = 796 y = '+height+' } quadTextureSprite = "GFX_dtp_card" font = "cg_16b" text = "'+k+'" alwaysTransparent = yes }'
        new,count=re.subn(pattern,replace,s)
        assert count==len(data[tag]);save(p,new)
    write_strings(m,'dtp_groups',loc)

def copy_edits(m):
    text={
    'dqnolw5a':('     Пакет группе…','     Group aid…','     分组支援…'),
    'dqntpa07':('    Ремонт группы…','    Group repair…','    批量维修…'),
    'dqjxmfbw':('     Завершить…','     Finish for group…','     批量完成…'),
    'dqhsf0px':('     Все техн.…','     All techs…','     全部科技…'),
    'dqfn3wxs':('Каждой выбранной державе\\n£energy£ 5000   £minerals£ 5000   £alloys£ 2000   £influence£ 300   £unity£ 1000\\nСначала откроется список. Общей отмены нет.','For each selected empire\\n£energy£ 5000   £minerals£ 5000   £alloys£ 2000   £influence£ 300   £unity£ 1000\\nReview recipients before granting. No group undo.','每个所选帝国获得\\n£energy£ 5000   £minerals£ 5000   £alloys£ 2000   £influence£ 300   £unity£ 1000\\n请先核对名单。无法批量撤销。'),
    'dqsv6d1g':('Полностью восстановить корпус, броню и щиты всех флотов выбранных держав. Сначала проверьте список.','Review recipients, then restore hull, armor and shields for all their fleets.','核对名单后，完全修复所选帝国全部舰队的船体、装甲和护盾。'),
    'dqwu95ct':('Завершить текущие исследования у выбранных держав. Список можно изменить перед подтверждением.','Finish active research for chosen empires. Edit the list before confirming.','完成所选帝国的当前研究。确认前可编辑名单。'),
    'dqv1ekdk':('Выдать каждой выбранной державе доступные ей технологии. Проверьте список. Общей отмены нет.','Grant available technologies to each chosen empire. Check the list. No group undo.','向每个所选帝国授予可用科技。请核对名单，操作无法批量撤销。'),
    'dq4eckxm':('Передать державе B все отмеченные системы, базы и обитаемые планеты. Проверьте имя B и число систем. Отмены после передачи нет.','Transfer every marked system, base and inhabited planet to B. Check B and the number of systems. No undo after transfer.','将所有标记的星系、基地和已殖民星球移交给 B。核对 B 和星系数。移交后无法撤销。'),
    'dqc6fmad':('Передать систем   §Y[From.dtp_mcount]§!     »     §Y[dtp_v_to.GetRealName]§!','Transfer §Y[From.dtp_mcount]§! systems to §Y[dtp_v_to.GetRealName]§!','将 §Y[From.dtp_mcount]§! 个星系移交给 §Y[dtp_v_to.GetRealName]§!'),
    'dqn8vo09':('Снести станции   •   систем   §Y[From.dtp_mcount]§!','Dismantle stations   •   Systems   §Y[From.dtp_mcount]§!','拆除空间站   •   星系数   §Y[From.dtp_mcount]§!'),
    'dq3o8j24':('§YУНИЧТОЖИТЬ§! колонии и станции   •   систем   [From.dtp_mcount]','§YDESTROY§! colonies and stations   •   Systems   [From.dtp_mcount]','§Y摧毁§!殖民地和空间站   •   星系数   [From.dtp_mcount]'),
    'dq3p7hic':('Применить ко всем отмеченным системам. Сверьте число и действие. «Отмена» справа сохранит системы без изменений.','Apply to all marked systems. Verify the count and action. Cancel on the right to leave them unchanged.','对所有标记星系生效。请核对数量和操作。点击右侧取消即可保留原状。'),
    'dtp_q_advanced_tt':('Открыть «Системы». Для быстрой правки гиперлинии отметьте ровно две системы. Передача всех меток действует на B.','Open Systems. Mark exactly two systems for a direct hyperlane edit. Marked systems transfer to B.','打开星系面板。仅标记两个星系即可快速编辑航道。移交时，全部已标记星系归 B。'),
    'dtp_b_stock_tt':('Открыть ресурсы для A. Нажмите «По списку», чтобы выбрать нескольких получателей.','Open resources for A. Choose “To group” for multiple recipients.','打开 A 的资源面板。点击“按名单”选择多个接收方。'),
    'dtp_b_invalid':('Проверьте права, список и параметры. При изменении настроек откройте выдачу заново.','Check access, list and settings. Reopen the grant if the settings changed.','检查权限、名单和参数。如果已更改设置，请重新打开发放面板。')}
    for folder in (m/'localisation').iterdir():
        j=langidx(folder);seen=set()
        def patch(q):
            if q[1]=='dq2ymj6k':
                suffix=('Если заняты все 16 мест DTP, освободите место и повторите попытку.','If all 16 DTP slots are occupied, try again when a slot is free.','若 DTP 的 16 个席位均已占用，请在有空位时重试。')
                return q[0][:-1]+'\\n'+suffix[j]+'"'
            if q[1]not in text:return q[0]
            seen.add(q[1]);return ' '+q[1]+':0 "'+text[q[1]][j]+'"'
        for f in folder.glob('*.yml'):
            s=rd(f);q=re.sub(r'(?m)^ (\w+):0 "(.*)"$',patch,s)
            if q!=s:save(f,q)
        assert set(text)==seen,set(text)-seen
def collapse(m):
    # Only exact duplicate generated symbols. Retain all stable dtp_* APIs
    # and keep symbols named explicitly by the shipped tests/generators.
    from collections import defaultdict
    reserved=set()
    for p in (m/'tools').glob('*.py'):
        reserved.update(re.findall(r'\b(?:dx|dz|dw)[a-z0-9]{5,8}\b',rd(p)))
    alias={}
    sources=list((m/'common').glob('*/*.txt'))+list((m/'events').glob('*.txt'))
    for t in ('scripted_triggers','scripted_effects'):
        by=defaultdict(list)
        for f in sorted((m/'common'/t).glob('*.txt')):
            s=rd(f)
            for q in re.finditer(r'(?ms)^((?:dx|dz|dw)[a-z0-9]{5,8}) = (\{.*?^\})',s):
                by[q[2]].append(q[1])
        for entries in by.values():
            if len(entries)<2:continue
            base=next((k for k in entries if k in reserved),entries[0])
            for k in entries:
                if k!=base and k not in reserved:alias[k]=base
    if not alias:return
    exp='(?:'+'|'.join(alias)+')'
    delete=re.compile('(?ms)^'+exp+r' = \{.*?^\}\s*')
    use=re.compile(r'\b'+exp+r'\b(?=\s*=\s*(?:yes|no|\{))')
    left=re.compile(r'\b'+exp+r'\b')
    reduced=0
    for p in sources:
        s=rd(p);t=use.sub(lambda q:alias[q[0]],delete.sub('',s))
        assert not left.search(t),(p,left.search(t)[0])
        if t!=s:save(p,t);reduced+=len(s.encode())-len(t.encode())
    print('Exact duplicate definitions removed',len(alias),'bytes',reduced)
