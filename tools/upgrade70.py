#!/usr/bin/env python3
"""DTP 12.7.0. Run after map_pick.py against clean files. See README."""
from review42 import rd,save,sub1,block,cv,sv,element,langidx,write_strings,pos
from pathlib import Path
import re,sys
def pointer(m):
    p=m/'common/scripted_actions/dtp_map_pick.txt'
    t=rd(p)
    for k in ('add','remove'):
        a='on_queued = on_dtp_pick_'+k+'\n    on_started = on_dtp_pick_stop'
        t=sub1(t,a,a.replace('pick_stop','pick_'+k+'_start'))
    save(p,t)
    p=m/'common/on_actions/dtp_map_pick.txt'
    save(p,rd(p).replace('on_dtp_pick_stop','on_dtp_pick_add_start')+'\non_dtp_pick_remove_start = {\n    events = { dtppick.7 }\n}\n')
    p=m/'events/dtp_map_pick.txt'
    old=rd(p);s='# DTP 12.7.0. Both hooks use exactly the same ID of the clicked system.\nnamespace = dtppick\n'
    for k,n,started,cond in [('add',1,False,'NOT = { has_star_flag = dtp_marked }'),('remove',2,False,'has_star_flag = dtp_marked'),('add',3,True,'NOT = { has_star_flag = dtp_marked }'),('remove',7,True,'has_star_flag = dtp_marked')]:
        phase='started' if started else 'queued'
        stop='from = { clear_orders = yes }' if started else ''
        s+='''
system_event = {
    id = dtppick.%d
    is_triggered_only = yes
    hide_window = yes
    trigger = { exists = from from = { dtp_pick_private = yes } }
    immediate = {
        log = "DTP PICK %s %s [This.GetName]"
        if = {
            limit = { %s from = { dtp_pick_ready = yes } }
            save_event_target_as = dtp_q_row_0
            from = { owner = { dtp_pick_write = yes } }
        }
        %s
    }
}
'''%(n,phase,k,cond,stop)
    save(p,s+'\n'+old[old.index('# Spawn one'):])
    p=m/'common/scripted_effects/dtp_map_pick.txt'
    t=rd(p).replace('from = {','event_target:dtp_q_row_0 = {').replace('[From.GetName]','[dtp_q_row_0.GetName]').replace('dtp_q_change = { R = 0 }','dtp_pick_direct = yes')
    # No nested event, no dependency on FROM travelling across a country_event.
    t+='''
dtp_pick_direct = {
    optimize_memory
    dtp_q_forget = yes
    event_target:dtp_q_row_0 = {
        save_global_event_target_as = dtp_q_was_0
        if = { limit = { has_star_flag = dtp_marked }
            dxbwigi = yes
            prev = { set_variable = { which = dtp_q_sign value = -1 } }
        }
        else = {
            dxt1mbj = yes
            prev = { set_variable = { which = dtp_q_sign value = 1 } }
        }
    }
    set_variable = { which = dtp_q_changed value = 1 }
}
'''
    save(p,t)
def private(m):
    p=m/'events/dtp_quick_marks.txt'
    save(p,sub1(rd(p),'\t\tdxgtkrc = yes','''        dxgtkrc = yes
        # Hide the shared red objects once, only on an explicit organizer click.
        if = {
            limit = { check_variable = { which = dtp_q_cmd value = 60 } }
            if = {
                limit = { NOT = { has_global_flag = dtp_starhide } }
                set_global_flag = dtp_starhide
                every_system = { limit = { has_star_flag = dtp_marked } dx8ptj4 = yes }
            }
            remove_country_flag = dtp_q_open
            set_variable = { which = dtp_q_cmd value = 1 }
        }'''))
    p=m/'common/system_tooltips/dtp_system_tooltips.txt'
    roles='OR = { has_country_flag = dtp_host has_country_flag = dtp_perm_planet }'
    save(p,sub1(rd(p),'success_text = dtp_marked_tt','success_text = dtp_marked_tt\n        OR = { NOT = { has_global_flag = dtp_starhide } from = { '+roles+' } }'))
    p=m/'common/scripted_effects/dtp_scripted_effects.txt'
    t=rd(p);k=block(t,'dxi5lic')
    save(p,sub1(t,k,sub1(k,'dxvgich = yes',roles)))
    return '''
dtp_circles = {
    potential = { from = { dtp_q_access = yes } }
    allow = { always = yes }
    effect = { hidden_effect = { dtp_q_send = { C = 60 } } }
}
dtp_diplomacy_all_label = {
    potential = { dzf1phm7 = yes from = { NOT = { has_country_flag = dtp_u_fed } } }
    allow = { always = yes }
    effect = { }
}
'''
def circles(t):
    # Both independent handles have origo UPPER_RIGHT. Keep the two headers
    # separated even before either has been dragged (1280 logical pixels).
    t=sub1(t,'name = "dtp_marks_grip"\nposition = { x = -490','name = "dtp_marks_grip"\nposition = { x = -656')
    anchor=re.search(r'(?m)^.*name="dtp_pick_start".*$',t)[0]
    t=sub1(t,anchor,element('dtp_circles',152,8,156,36,'btn_on','dtp_circles','dtp_circles_tt')+'\n'+anchor)
    for i in range(10):
        row=re.search(r'(?m)^.*name="dtp_q_r1_'+str(i)+'_00".*$',t)[0]
        y=int(re.search(r'position=\{x=-48 y=(\d+)',row)[1])
        n='dtp_q_hot'+str(i)
        a=re.search(r'(?m)^.*name="'+n+'".*$',t)[0]
        b=element(n,-48,y+(2 if i==0 else 1),30,30,'btn_key','dtp_circle','dtp_circle_tt').replace(' clicksound=',f' shortcut="alt+{i}" clicksound=')
        t=sub1(t,a,b)
    def shrink(q):
        l=q[0];w=int(re.search(r'size=\{x=(\d+)',l)[1])
        assert 'position={x=-48 ' in l,l
        return pos(l,-14,w-34)
    return re.sub(r'(?m)^.*name="dtp_q_r\d+_\d_\d\d".*$',shrink,t)
def gui(t,g):
    small='name="dtp_b_head" position={x=-668 y=99}' in t
    Y=lambda v:56+round((v-56)*.86) if small else v
    def new(q):
        l=q[0];n=q[1]
        if n.startswith('dtp_v41_'):
            if n and 'scale=' not in l:
                for gfx,scale in [('GFX_planet_type_continental','0.55'),('GFX_ship_size_military_8','0.68'),('GFX_ship_size_colonizer','0.68')]:
                    if gfx in l:l=l.replace(' effect=',f' scale={scale} effect=')
        if n in sizes:l=pos(l,*sizes[n])
        if n in rows:
            l=re.sub(r'position=\{x=(-?\d+) y=\d+',lambda a:'position={x='+a[1]+' y='+str(Y(rows[n])),l)
            if n=='dqmw2ift':l=l.replace('effect="dqn1t0qf"','effect="dtp_diplomacy_all_label"').replace('format=left','format=left alwaysTransparent=yes')
        return l
    sizes={'dq180scz':(-836,284),'dqoi186k':(-544,71),'dqwqyka4':(-465,218),'dql7arpb':(-238,140)}
    rows={n:670 for n in ('dqhj12tj','dq2rmbi6','dqakin09','dqf4muj3')}
    rows['dqmw2ift']=631
    t=re.sub('(?m)^.*?name="([^"]+)".*$',new,t)
    a=re.search(r'(?m)^.*name="dtp_b_cancel".*$',t)[0]
    return circles(sub1(t,a,g(small,t)+'\n'+a))

def copy(m):
    changes={
    'dqoi186k':('§g12.7.0§!',)*3,
    'dql7arpb':('§RПринудительно§!','§RForce mode§!','§R强制模式§!'),
    'dqwqyka4':('§RНет доступа§!','§RAccess denied§!','§R无权限§!'),
    'dqmw2ift':('§YВсе игроки§!   §gДействия между всеми живыми игроками. Федерация не требуется.§!','§YAll players§!   §gAffects every pair of living players, regardless of federation.§!','§Y全体玩家§!   §g对所有存活玩家之间的关系生效，无需加入联邦。§!'),
    'dqhj12tj':('   Перемирие','   Truce','   停战'),
    'dq2rmbi6':('   Контакты','   Make contact','   建立通讯'),
    'dqakin09':('   Открыть границы','   Open borders','   开放边境'),
    'dqf4muj3':('   Отношения +100','   Opinion +100','   好感度 +100'),
    'dtp_u_give_tt':('Каждая отмеченная держава получит сумму с панели «Число» один раз. Сначала выбраны игроки. Проверьте имена и количество перед выдачей.','Each selected empire gets the amount on the number pad once. Players are selected by default. Check names and the total before granting.','每个选中的帝国将一次性获得数字面板上的数量。默认选择所有玩家，发放前请核对名单和数量。'),
    'dtp_u_income_tt':('Каждой отмеченной державе в месяц начисляется указанная сумма. Срок в годах, 0 означает бессрочно. Заменяет прежний доход DTP по этому ресурсу.','Each selected empire receives the displayed amount per month for the chosen years. Zero means permanent. Replaces its previous DTP income for this resource.','每个选中的帝国按月获得面板上的数量。期限以年计，0 为永久。替换此资源原有的 DTP 月收入。'),
    'dtp_u_reload_tt':('Обновить список держав на этой странице после изменения состава галактики.','Refresh this page after empires join or leave the galaxy.','帝国发生变化后，刷新当前页名单。'),
    }
    changes.update({
    'dtp_b_count':('Держав   §Y[From.dtp_b_total]§!','Empires   §Y[From.dtp_b_total]§!','帝国   §Y[From.dtp_b_total]§!'),
    'dtp_u_drag_tt':('Тяните за |||, чтобы переместить панель. Alt+K открывает список. Кнопка «Кружки» скрывает публичные маркеры. Выберите строку или кружок без входа в систему.','Drag ||| to move. Alt+K opens the list. Organizer marks hides public markers. Select a row or a circle without entering a system.','拖动 ||| 移动面板。Alt+K 打开列表。“组织者标记”隐藏公共标记。点击行或圆圈，无需进入星系。'),
    'dtp_pick_undo_tt':('Вернуть последнее изменение метки из «Прицела». Любая следующая правка общих меток заменит эту отмену.','Undo the latest pointer mark change. Another edit of shared marks replaces this undo.','撤销瞄准器上一次标记操作。再次编辑共享标记后将无法撤销此次操作。'),
    'dtp_v_go_link_tt':('Создать гиперлинию между двумя отмеченными системами. Метки сохранятся.','Connect the two marked systems with a hyperlane. Both marks stay.','在两个标记星系之间建立超空间航道。保留标记。'),
    'dtp_v_go_cut_tt':('Удалить гиперлинию между отмеченными системами. Система может оказаться отрезанной.','Remove the hyperlane between the marked systems. A system may become isolated.','移除两个标记星系之间的超空间航道。这可能会使星系孤立。'),
    'dtp_q_context_tt':('Открыть список вокруг системы этого объекта. Метки и соседние системы доступны на панели.','Center the list on this object’s system. Manage marks and neighbors in the panel.','以该对象所在星系为中心打开列表。可在面板中标记并查看相邻星系。'),
    })
    for i,num in enumerate(['-10','-1','+1','+10']):
        changes['dtp_u_ships'+str(i)]=('Изменить количество кораблей на '+num+'. Создание запускается отдельно.','Change ship count by '+num+'. Build separately.','调整舰船数量 '+num+'。需要另行点击建造。')

    for n,r,e,z in [
    ('dqg5btpb','Этики и власть','Ethics and authority','思潮与权力制度'),('dq9pbixx','Создание державы','Empire creation','创建帝国'),('dqafex18','Черты вида A','Species traits of A','A 的物种特质'),('dqmws5yi','Права вида A','Species rights of A','A 的物种权利'),
    ('dqxop5bo','Классы и портреты','Classes and portraits','类别与肖像'),('dqhvkxbv','Облик и название','Appearance and name','外观与名称'),('dq406c9u','Черты • уровень • возраст','Traits • level • age','特质 • 等级 • 年龄'),('dq60abrs','По одной или все','One or all','单项或全部'),
    ('dq2i0c6z','Создание и принципы','Founding and tenets','创建与宗旨'),('dqyyt4q5','Проекты • флот F • армии','Designs • fleet F • armies','设计 • 舰队 F • 陆军'),('dqn8zurr','Класс планеты','Planet class','行星类型'),('dql897p9','Размер и владелец','Size and owner','规模与所有者'),
    ('dqgihsbv','Звезда и станции','Star and stations','恒星与空间站'),('dqa0wlqg','Ресурсы и орбита','Resources and orbit','资源与轨道'),('dql2gzs4','В подходящий район','Compatible district','兼容区划'),('dq8k7jgi','Связи систем','System links','星系连接'),('dqzq12ap','Угрозы и ситуации','Threats and situations','威胁与局势')]:
        changes[n]=tuple('§g'+s+'§!' for s in (r,e,z))
    for k,res in zip('dq07fu30 dq186lib dq1yag6k dq5hf22f dqtc1oy5 dqyure16'.split(),['energy','unity','alloys','influence','consumer_goods','minerals']):
        icon='£'+res+'£ '
        changes[k]=(icon+'Выдать державе A сумму с панели «Число» один раз. Для нескольких держав откройте «Выдачи».',icon+'Give A the amount on the number pad once. Use Grants for multiple empires.',icon+'向 A 一次性发放数字面板上的数量。可用“发放”选择多个帝国。')
    for folder in (m/'localisation').iterdir():
        j=langidx(folder)
        used=set()
        def rewrite(q):
            key=q[1];old=q[2]
            if key in changes:used.add(key);new=changes[key][j]
            elif re.fullmatch(r'dtp_q_r\d+_\d_\d\d_t',key):
                # tooltipText may not resolve event_target placeholders. The row carries the system name.
                k=key.split('_');i=k[3];remove=k[4][0]=='1'
                new='§YAlt+'+i+'§!    '+(('Снять общую метку с этой системы.','Remove this system’s shared mark.','移除此星系的共享标记。') if remove else ('Отметить эту систему для организаторов.','Mark this system for organizers.','为组织者标记此星系。'))[j]
            elif re.fullmatch(r'dtp_q_r\d+_\d_\d\d',key):new="   "+old.strip().replace('     ','  ').replace('   ','  ')
            else:return q[0]
            return ' '+key+':0 "'+new+'"'
        for f in folder.glob('*.yml'):
            t=rd(f);s=re.sub(r'(?m)^ (\w+):0 "(.*)"$',rewrite,t)
            if t!=s:save(f,s)
        assert not (changes.keys()-used),(folder,changes.keys()-used)
    return {
    'dtp_circles':('Кружки • орг.','Organizer marks','组织者标记'),
    'dtp_circles_tt':('Открыть переносной список без корабля. Нажмите кружок рядом с системой. Скрывает общие красные значки для всех до включения в «Системах». Метки общие для хоста и помощников с правом «Планеты».','Open the movable list without a ship. Click a circle beside a system. Hides public red markers for everyone until restored in Systems. Marks are shared by the host and assistants with Planets access.','无需舰船即可打开可移动的星系列表。点击星系旁的圆圈。公共红色图标将对所有人隐藏，可在“星系”中恢复。主持人与拥有行星权限的助手共享标记。'),
    'dtp_circle':('§G○§!',)*3,
    'dtp_circle_tt':('Изменить метку одной системы. Плюс в строке ставит метку, минус снимает. Повторный щелчок отменит изменение, если строка не сместилась.','Toggle one system. The plus in the row adds a mark, the minus removes it. Click again to reverse if the row has not moved.','切换此星系的标记。行内加号表示添加，减号表示移除。若该行位置不变，再次点击即可撤销。')
    }
def static_hints(m,strings):
    # Dynamic substitutions work in labels, but not in all tooltipText contexts.
    loc=dict(re.findall(r'(?m)^ (\w+):0 "(.*)"$','\n'.join(rd(f)for f in (m/'localisation/russian').glob('*.yml'))))
    out={}
    for key,text in loc.items():
        if '[' not in text:continue
        if 'GetSpeciesName]' in text and 'держава A' in text:out[key]='dtp_hint_a'
        elif re.fullmatch(r'dtp_b_picker\d+',key):out[key]='dtp_u_name_tt'
        elif re.fullmatch(r'dtp_b_recipient\d+',key):out[key]='dtp_hint_a'
        elif re.fullmatch(r'dtp_b_row\d+',key):out[key]='dtp_hint_row'
        elif re.fullmatch(r'dtp_v_hint\d+',key):out[key]='dtp_hint_toggle'
    strings.update(
    dtp_hint_a=('Личный бонус применяется к указанной державе A. Смена B не меняет получателя. Группу можно выбрать в «Выдачах».','Individual bonuses apply to the displayed empire A. Changing B has no effect on the recipient. Use Grants to choose a group.','单项加成对显示的帝国 A 生效。更改 B 不会改变接收者。可在发放中选择多个帝国。'),
    dtp_hint_row=('Эта держава входит в список. Нажмите «Изменить список», чтобы исключить её.','This empire is on the list. Use Edit list to exclude it.','该帝国在名单内。可通过编辑名单将其排除。'),
    dtp_hint_toggle=('Включить эту державу в список или исключить её. A и B сохранятся. Нажмите «Проверить список» перед подтверждением.','Include or exclude this empire. A and B are preserved. Review the list before confirming.','添加或排除此帝国。保留 A 和 B，确认前请核对名单。'),
    dtp_circle_on=('§Y●§!',)*3)
    return out
def dots(t):
    regs=[];controls=[]
    for i in range(10):
        n='dtp_circle_on_'+str(i)
        r=re.search(r'name="dtp_q_hot'+str(i)+r'" position=\{x=-48 y=(\d+)',t)
        assert r
        controls.append(element(n,-48,int(r[1]),30,30,'label','dtp_circle_on',passive=True))
        tests=[]
        for seat in range(1,17):
            target='event_target:dtp_q_'+str(seat)+'_'+str(i)
            tests.append('AND = { from = { '+cv('dtp_pidx',seat)+' } exists = '+target+' '+target+' = { has_star_flag = dtp_marked } }')
        regs.append(n+' = {\n    potential = { dtp_q_visible = yes OR = { '+' '.join(tests)+' } }\n    allow = { always = yes }\n    effect = { }\n}')
    anchor=next(l for l in t.splitlines() if 'name="dtp_q_r1_9_00"' in l)
    return sub1(t,anchor,'\n'.join(controls)+'\n'+anchor),'\n'.join(regs)+'\n'


def revoke_badges(m,strings):
    p=m/'common/button_effects/dtp_recipients.txt'
    t=rd(p);s=[]
    for i in range(1,11):
        n='dtp_b_row'+str(i)
        a=block(t,n)
        for tag,test in [('keep','<'),('revoke','>=')]:
            s.append(a.replace(n+' = {','dtp_tag_'+tag+str(i)+' = {',1).replace('dtp_b_live = yes','dtp_b_live = yes from = { '+cv('dtp_b_kind',8,test)+' }'))
    a=block(t,'dtp_b_notice')
    t=sub1(t,a,a.replace('dtp_b_live = yes','dtp_b_live = yes from = { '+cv('dtp_b_kind',7,'<')+' }'))
    for tag,test in [('keep','='),('revoke','>')]:
        s.append(a.replace('dtp_b_notice','dtp_notice_'+tag).replace('dtp_b_live = yes','dtp_b_live = yes from = { '+cv('dtp_b_kind',7,test)+' }'))
    save(p,t)
    strings.update(
    dtp_revoke_tag=('§RСнять§!','§RRemove§!','§R移除§!'),
    dtp_notice_keep=('Все страницы   •   Выдача по одному разу. Снять позже можно только модификаторы DTP.','All pages   •   One grant per empire. Only DTP modifiers can be revoked later.','所有页面   •   每个帝国仅一次。之后只能移除 DTP 修正。'),
    dtp_notice_revoke=('§HВсе страницы§!   •   Эффекты будут сняты у всех держав из списка. Проверьте имена.','§HAll pages§!   •   Remove effects from every listed empire. Verify all names.','§H所有页面§!   •   将移除所有名单内帝国的效果。请核对名称。'))
    return '\n'+'\n'.join(s)+'\n'
def badges(t):
    def one(q):
        n=q[1]
        a=q[0].replace('effect="dtp_b_row'+n+'"','effect="dtp_tag_keep'+n+'"')
        b=a.replace('dtp_tag_keep','dtp_tag_revoke').replace('name="dtp_b_yes','name="dtp_tag_revoke').replace('buttonText="dtp_b_yes"','buttonText="dtp_revoke_tag"').replace('GFX_dtp_btn_go','GFX_dtp_btn_danger')
        return a+'\n'+b
    t,n=re.subn(r'(?m)^.*?name="dtp_b_yes(\d+)".*$',one,t)
    assert n==10
    a=next(l for l in t.splitlines() if 'name="dtp_b_notice"' in l)
    return sub1(t,a,'\n'.join([a,a.replace('dtp_b_notice','dtp_notice_keep'),a.replace('dtp_b_notice','dtp_notice_revoke')]))


def apply(mods):
    m=mods[0]
    assert not (m/'common/button_effects/dtp_gifts.txt').exists()
    pointer(m);extra=private(m)
    strings=copy(m)
    from gifts70 import gifts
    aliases=static_hints(m,strings)
    layout=gifts(m,strings)
    b=m/'common/button_effects/dtp_gifts.txt'
    save(b,rd(b)+extra+revoke_badges(m,strings))
    write_strings(m,'dtp_gifts',strings)
    for mod in mods:
        f=mod/'interface/dtp_planet_editor.gui'
        t=badges(gui(rd(f),layout))
        t,buttons=dots(t)
        if mod==m:save(b,rd(b)+buttons)
        t=re.sub('tooltipText="(\\w+)"',lambda q:'tooltipText="'+aliases.get(q[1],q[1])+'"',t)
        save(f,t)
        for name in ['dtp_editor_windows.gui','dtp_planet_windows.gui']:
            p=mod/'interface'/name
            if not p.exists():continue
            t=rd(p)
            t,n=re.subn(r'(position=\{x=780 y=\d+\} size=\{x=)316( y=\d+\})',r'\g<1>232\2',t)
            assert n>0
            save(p,t)
        for f in [mod/'descriptor.mod',mod.parent/(mod.name+'.mod'),mod/'README.txt']:
            if f.is_file():save(f,rd(f).replace('12.6.0','12.7.0'))
    print(m,'12.7.0',len(strings),'keys')
if __name__=='__main__':apply([Path(s)for s in sys.argv[1:]])
