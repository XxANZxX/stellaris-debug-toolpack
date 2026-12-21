#!/usr/bin/env python3
"""DTP 12.6.0 | map target mode. Upgrade a clean 12.5.0 layout.
python3 -B dtp_toolpack/tools/map_pick.py dtp_toolpack [dtp_toolpack_uiod]
"""
from pathlib import Path
import re,sys
from review42 import rd,save,element,sub1,block,write_strings,langidx
TITLE='# Debug Toolpack 12.6.0 | System targeting on the galaxy map\n'
def put(m,folder,s):
    p=m/folder/'dtp_map_pick.txt'
    p.parent.mkdir(parents=True,exist_ok=True)
    save(p,TITLE+s.strip()+'\n')
def design(m):
    # A private sensor grants only this event design the two native order types.
    # No replacement of science ship sizes, fleet view, other sensors or core actions.
    put(m,'common/component_templates','''
utility_component_template = {
    key = "DTP_PICK_SENSOR"
    size = medium
    icon = "GFX_ship_part_sensor_1"
    icon_frame = 1
    hidden = yes
    power = 0
    sensor_range = 1
    hyperlane_range = 2
    component_set = "sensor_components"
    scripted_action = {
        dtp_pick_add
        dtp_pick_remove
    }
    ai_weight = { weight = 0 }
}
''')
    put(m,'common/global_ship_designs','''
ship_design = {
    name = "DTP_MapPointer"
    is_event_design = yes
    ship_size = science
    section = {
        template = "DEFAULT_SCIENCESHIP_SECTION"
        slot = "mid"
    }
    required_component = "SHIP_THRUSTER_4"
    required_component = "DTP_PICK_SENSOR"
    required_component = "HYPER_DRIVE_1"
}
''')
    actions=[]
    for op,key,icon,sel in [('add','ALT+T','action_button_arkship_subspace_image','action_button_arkship_subspace_image'),('remove','ALT+R','order_button_stop','order_button_stop')]:
        k='dtp_pick_'+op
        actions.append(f'''{k} = {{
    user_scope = fleet
    scope = galactic_object
    on_queued = on_{k}
    on_started = on_dtp_pick_stop
    button_visible = {{ has_fleet_flag = dtp_pick_tool }}
    button_clickable = {{
        custom_tooltip = {{
            fail_text = dtp_pick_unavailable
            dtp_pick_ready = yes
        }}
    }}
    possible = {{
        from = {{ dtp_pick_ready = yes }}
    }}
    icon = GFX_fleet_{icon}
    icon_selected = GFX_fleet_{sel}
    tooltip = {k}_tt
    activity_key = {k}
    progress_activity_key = {k}
    context_menu_name = {k}
    click_to_act_key = {k}_click
    shortcut = "{key}"
    cooldown = 0
    wait = no
    slot = 0
}}''')
    put(m,'common/scripted_actions','\n\n'.join(actions))
    put(m,'common/on_actions','''
on_dtp_pick_add = {
    events = { dtppick.1 }
}
on_dtp_pick_remove = {
    events = { dtppick.2 }
}
on_dtp_pick_stop = {
    events = { dtppick.3 }
}
''')

def guards(m):
    put(m,'common/scripted_triggers','''
# Country. Reject orders from other seats, AI and revoked operators, even in old saves.
dtp_pick_operator = {
    optimize_memory
    dtp_q_access = yes
    NOT = { has_country_flag = dtp_v_blocked }
    check_variable = { which = dtp_pidx value >= 1 }
    check_variable = { which = dtp_pidx value <= 16 }
}
# Fleet. A mixed fleet or a fleet on loan must never be stopped or destroyed.
dtp_pick_private = {
    optimize_memory
    has_fleet_flag = dtp_pick_tool
    exists = owner
    OR = {
        NOT = { exists = controller }
        controller = { is_same_value = prev.owner }
    }
    any_owned_ship = { has_ship_flag = dtp_pick_hull }
    NOT = { any_owned_ship = { NOT = { has_ship_flag = dtp_pick_hull } } }
}
dtp_pick_ready = {
    optimize_memory
    dtp_pick_private = yes
    owner = {
        has_country_flag = dtp_pick_on
        dtp_pick_operator = yes
    }
}
dtp_pick_anchor = {
    optimize_memory
    exists = capital_scope
    capital_scope = { exists = solar_system }
}
dtp_pick_can_remove = {
    optimize_memory
    NOT = {
        any_owned_fleet = {
            has_fleet_flag = dtp_pick_tool
            OR = {
                exists = leader
                is_in_combat = yes
                NOT = { dtp_pick_private = yes }
            }
        }
    }
}
dtp_pick_back = {
    optimize_memory
    has_country_flag = dtp_q_undo
    NOT = { has_global_flag = dtp_q_dirty }
    exists = event_target:dtp_q_was_0
    check_variable = { which = dtp_q_saved value = 1 }
}
''')
    # No every_owned_fleet or any_owned_fleet on inactive HUD controls.
    base='from = { dtp_q_access = yes NOT = { has_country_flag = dtp_open } }'
    live='from = { has_country_flag = dtp_pick_on NOT = { has_country_flag = dtp_open } NOT = { has_country_flag = dtp_ed_open } NOT = { has_country_flag = dtp_pe_open } is_ai = no }'
    ready='from = { dtp_pick_operator = yes }'
    prev='from = { dtp_pick_back = yes }'
    def btn(name,cond,guard='always = yes',id=0):
        act='hidden_effect = { from = { country_event = { id = dtppick.%d } } }'%id if id else ''
        return 'dtp_pick_'+name+' = {\n    potential = { '+cond+' }\n    allow = { '+guard+' }\n    effect = { '+act+' }\n}'
    put(m,'common/button_effects','\n\n'.join([
        btn('start',base+' from = { NOT = { has_country_flag = dtp_pick_on } }','custom_tooltip = { fail_text = dtp_pick_no_home from = { dtp_pick_anchor = yes } }',4),
        btn('stop',live+' from = { NOT = { has_country_flag = dtp_pick_busy } }',id=5),
        btn('retry',live+' from = { has_country_flag = dtp_pick_busy }',id=5),
        btn('hint',live+' '+ready),
        btn('help',live+' '+ready+' NOT = { '+prev+' }'),
        btn('undo',live+' '+ready+' '+prev,'always = yes',6)
    ]))

def fleet_events():
    return '''
# Spawn one dedicated pointer at the operator's capital. Reuse an existing one.
country_event = {
    id = dtppick.4
    hide_window = yes
    is_triggered_only = yes
    trigger = {
        dtp_q_access = yes
        NOT = { has_country_flag = dtp_pick_on }
        NOT = { has_country_flag = dtp_open }
        dtp_pick_anchor = yes
    }
    immediate = {
        dxxohrp = yes
        if = {
            limit = { dtp_pick_operator = yes }
            if = {
                limit = { NOT = { any_owned_fleet = { has_fleet_flag = dtp_pick_tool } } }
                save_event_target_as = dtp_pick_actor
                capital_scope = { save_event_target_as = dtp_pick_origin }
                create_fleet = {
                    name = "dtp_pick_fleet"
                    effect = {
                        set_owner = event_target:dtp_pick_actor
                        create_ship = {
                            name = "dtp_pick_fleet"
                            design = "DTP_MapPointer"
                            graphical_culture = owner
                        }
                        set_fleet_flag = dtp_pick_tool
                        every_owned_ship = { set_ship_flag = dtp_pick_hull }
                        set_fleet_stance = passive
                        set_location = { target = event_target:dtp_pick_origin distance = 25 angle = 90 }
                    }
                }
            }
            if = {
                limit = { any_owned_fleet = { dtp_pick_private = yes } }
                remove_country_flag = dtp_pick_busy
                set_country_flag = dtp_pick_on
                log = "DTP PICK ready [This.GetName]"
            }
            else = { log = "DTP PICK unavailable [This.GetName]" }
        }
    }
}
# Dismissal is available to the original owner after their GM rights expire.
country_event = {
    id = dtppick.5
    hide_window = yes
    is_triggered_only = yes
    trigger = {
        is_ai = no
        has_country_flag = dtp_pick_on
    }
    immediate = {
        if = {
            limit = { dtp_pick_can_remove = yes }
            remove_country_flag = dtp_pick_on
            remove_country_flag = dtp_pick_busy
            every_owned_fleet = {
                limit = {
                    dtp_pick_private = yes
                    NOT = { exists = leader }
                    NOT = { is_in_combat = yes }
                }
                destroy_fleet = this
            }
            log = "DTP PICK closed [This.GetName]"
        }
        else = { set_country_flag = dtp_pick_busy }
    }
}
country_event = {
    id = dtppick.6
    hide_window = yes
    is_triggered_only = yes
    trigger = {
        has_country_flag = dtp_pick_on
        dtp_pick_operator = yes
        dtp_pick_back = yes
    }
    immediate = {
        set_variable = { which = dtp_q_cmd value = 42 }
        dtp_q_edit = yes
        set_variable = { which = dtp_q_cmd value = 0 }
    }
}
'''


def actions(m):
    # system_event receives the clicked system as THIS and the action's
    # fleet as FROM. Subsequent country_event has the clicked system as FROM.
    events=['namespace = dtppick\n']
    for i,op in enumerate(('add','remove'),1):
        need='NOT = { has_star_flag = dtp_marked }' if i==1 else 'has_star_flag = dtp_marked'
        # Neither mark-on-arrival nor a second toggle in on_started/completed.
        events.append('''system_event = {
    id = dtppick.%d
    hide_window = yes
    is_triggered_only = yes
    trigger = {
        exists = from
        from = { dtp_pick_ready = yes }
        %s
    }
    immediate = {
        log = "DTP PICK %s target [This.GetName]"
        from = {
            save_event_target_as = dtp_pick_source
            owner = { country_event = { id = dtppick.%d } }
        }
    }
}'''%(i,need,op,i+6))
        events.append('''country_event = {
    id = dtppick.%d
    hide_window = yes
    is_triggered_only = yes
    trigger = {
        has_country_flag = dtp_pick_on
        dtp_pick_operator = yes
        exists = event_target:dtp_pick_source
        event_target:dtp_pick_source = {
            dtp_pick_ready = yes
            owner = { is_same_value = root }
        }
        exists = from
        from = { is_scope_type = galactic_object %s }
    }
    immediate = {
        from = { save_event_target_as = dtp_q_row_0 }
        dtp_pick_write = yes
    }
}'''%(i+6,need))
    events.append('''# Clearing only this disposable fleet's order prevents travel to the target.
system_event = {
    id = dtppick.3
    hide_window = yes
    is_triggered_only = yes
    trigger = { exists = from from = { dtp_pick_private = yes } }
    immediate = {
        from = { clear_orders = yes }
        log = "DTP PICK stopped pointer for [This.GetName]"
    }
}''')
    put(m,'events','\n\n'.join(events+[fleet_events()]))
    # Fast path only for additions with the previous global list still in sync.
    # Removal and lost cache state rebuild through the original 12.5 code.
    fx=rd(m/'common/scripted_effects/dtp_quick_marks.txt')
    sync=block(fx,'dtp_q_sync')
    publish=re.search(r'(?m)^\s*(\w+) = yes\s*\n\s*set_global_flag = dtp_q_slots_ready',sync)[1]
    assert len(set(re.findall(r'save_global_event_target_as = dtp_ml_(\d+)',sync)))==30
    assert 'dtp_q_change = {' in fx
    slots='\n'.join('    %s = { limit = { check_variable = { which = dtp_mcount value = %s } } from = { save_global_event_target_as = dtp_ml_%s } }'%('if' if n==1 else 'else_if',n,n) for n in range(1,31))
    put(m,'common/scripted_effects','''
dtp_pick_append = {
    optimize_memory
    change_variable = { which = dtp_mcount value = 1 }
%s
    %s = yes
}

dtp_pick_write = {
    optimize_memory
    set_variable = { which = dtp_q_changed value = 0 }
    set_variable = { which = dtp_q_cmd value = 20 }
    if = {
        limit = {
            from = { NOT = { has_star_flag = dtp_marked } }
            has_country_flag = dtp_u_counted
            has_global_flag = dtp_q_slots_ready
            NOT = { has_global_flag = dtp_q_dirty }
            OR = {
                AND = { check_variable = { which = dtp_mcount value = 0 } NOT = { exists = event_target:dtp_ml_1 } }
                AND = { check_variable = { which = dtp_mcount value = 1 } exists = event_target:dtp_ml_1 NOT = { exists = event_target:dtp_ml_2 } }
                AND = { check_variable = { which = dtp_mcount value >= 2 } exists = event_target:dtp_ml_1 exists = event_target:dtp_ml_2 }
            }
        }
        dtp_q_change = { R = 0 }
        if = { limit = { check_variable = { which = dtp_q_changed value = 1 } } dtp_pick_append = yes }
    }
    else = {
        dtp_q_change = { R = 0 }
        if = { limit = { check_variable = { which = dtp_q_changed value = 1 } } dtp_q_sync = yes }
    }
    if = {
        limit = { check_variable = { which = dtp_q_changed value = 1 } }
        set_country_flag = dtp_q_undo
        set_variable = { which = dtp_q_saved value = 1 }
        log = "DTP PICK applied [This.GetName] target=[From.GetName] diff=[This.dtp_q_sign] total=[This.dtp_mcount]"
    }
    set_variable = { which = dtp_q_cmd value = 0 }
}
'''%(slots,publish))

def hud(mod):
    f=mod/'interface/dtp_planet_editor.gui'
    s=rd(f)
    # Anchor beside the marks grip, outside the list and the main DTP panel.
    layout=[]
    for n,x,w,style,passive in [
        ('start',-127,121,'btn_go',False),
        ('stop',-127,121,'btn_warn',False),
        ('retry',-127,121,'btn_danger',False),
        ('hint',-307,174,'card',True),
        ('help',-575,262,'card',True),
        ('undo',-575,262,'btn',False)
    ]:
        k='dtp_pick_'+n
        layout.append(element(k,x,8,w,36,style,k,'' if passive else k+'_tt',k,passive))
    line=next(l for l in s.splitlines() if 'name="dtp_q_launch0"' in l)
    save(f,sub1(s,line,'\n'.join(layout+[line])))


def language(m):
    loc={}
    def row(k,ru,en,zh):
        loc['dtp_pick_'+k]=(ru,en,zh)
    row('start','Прицел','Map tool','星图标记')
    row('start_tt',
        r'§YОтметить систему с карты§!\nСоздать у столицы один служебный корабль «Прицел DTP». Выберите его в списке флотов справа.\n§GAlt+T§! и ЛКМ по звезде ставят метку. §HAlt+R§! и ЛКМ снимают её. Можно использовать кнопки корабля. Для новой цели снова выберите команду.\nМетки общие. Служебный корабль можно убрать отдельно. Требуется доступ к планетам и системам.',
        r'§YMark systems on the galaxy map§!\nCreate one DTP Pointer at your capital. Select it in the outliner.\n§GAlt+T§! then left-click a star to mark it. §HAlt+R§! then left-click to erase. You can also use its action buttons. Select the command again for the next star.\nMarks are shared. Dismiss the ship separately. Requires planet and system access.',
        r'§Y在星图上标记星系§!\n在首都生成一艘“DTP 标记器”。在右侧信息概览中选中它。\n按 §GAlt+T§! 后左键点击恒星进行标记。按 §HAlt+R§! 后左键点击恒星取消标记。也可以使用舰队按钮。每次选择新目标前请重新启动指令。\n所有人共享标记。可单独移除标记器。需要行星和星系管理权限。')
    row('stop','Убрать прицел','Dismiss tool','收起标记器')
    row('stop_tt',
        r'Убрать служебный корабль «Прицел DTP». Метки и обычные флоты сохранятся.\nЕсли корабль потерян, выключите прицел и включите его снова. Для удаления снимите лидера и дождитесь окончания боя.',
        r'Remove the DTP Pointer ship. Marks and regular fleets are kept.\nIf the ship is lost, dismiss the tool and start it again. Unassign its leader and wait for combat to end first.',
        r'移除 DTP 标记器。保留所有标记和普通舰队。\n若舰船丢失，请先收起再重新启用。移除前请解除领袖指派并等待战斗结束。')
    row('no_home','Нужна столица для размещения прицела.','The pointer requires a capital to spawn.','需要首都才能部署标记器。')
    row('retry','Занят • убрать','Busy • Retry','忙碌 • 重试')
    row('retry_tt','Снимите лидера и нажмите ещё раз, чтобы убрать прицел. Нужен отдельный корабль вне боя под вашим управлением. Метки сохранятся.','Unassign the leader and click to dismiss. The pointer must be separate, under your control and out of combat. Marks are kept.','请移除领袖后点击重试。标记器须单独编队、处于你的控制下且未在战斗中。所有标记均会保留。')
    row('unavailable','Выберите только «Прицел DTP» и проверьте право «Планеты и системы». Закройте отдельные редакторы.','Select the DTP Pointer alone. Check planet and system permissions and close separate editors.','请单独选中 DTP 标记器，检查行星和星系管理权限，并关闭其他编辑器。')
    row('fleet','Прицел DTP','DTP Pointer','DTP 标记器')
    row('help','Выберите «Прицел DTP» справа','Select DTP Pointer in outliner','在右侧信息概览中选中 DTP 标记器')
    row('hint','§G+ Alt+T§!   §H− Alt+R§!   ЛКМ','§G+ Alt+T§!    §H− Alt+R§!    LMB','§G+ Alt+T§!   §H− Alt+R§!   左键')
    row('undo','Отмена   •   [dtp_q_was_0.GetName]','Undo   •   [dtp_q_was_0.GetName]','撤销   •   [dtp_q_was_0.GetName]')
    row('undo_tt',r'§Y[dtp_q_was_0.GetName]§!\nВернуть состояние метки до последнего изменения. Следующая правка общих меток заменит эту отмену.',
        r'§Y[dtp_q_was_0.GetName]§!\nRestore the previous mark state. Another edit to shared marks replaces this undo.',
        r'§Y[dtp_q_was_0.GetName]§!\n恢复上次变更前的标记状态。下次编辑共享标记时将替换本次撤销记录。')
    row('add','DTP   •   Отметить систему','DTP   •   Mark system','DTP   •   标记星系')
    row('remove','DTP   •   Снять метку','DTP   •   Unmark system','DTP   •   取消星系标记')
    row('add_click','ЛКМ по звезде, чтобы поставить метку DTP','Left-click a system to add a DTP mark','左键点击星系以添加 DTP 标记')
    row('remove_click','ЛКМ по звезде, чтобы снять метку DTP','Left-click a system to remove its DTP mark','左键点击星系以移除 DTP 标记')
    row('add_tt',
        r'§GПоставить метку   Alt+T§!\nНа карте нажмите ЛКМ по нужной звезде. Отметится только выбранная система, без промежуточных. Повторный приказ не снимает метку.\nМетка общая. Вернуть можно кнопкой «Отмена» или через Alt+R.',
        r'§GMark   Alt+T§!\nLeft-click a star on the galaxy map to add a shared mark. Only the target system is marked. Repeating the order keeps it marked.\nUse Undo or Alt+R to remove the mark.',
        r'§G标记   Alt+T§!\n在星图上左键点击恒星。只有目标星系会被标记，沿途星系不变。重复指令不会移除标记。\n所有人共享标记。使用撤销按钮或 Alt+R 可取消标记。')
    row('remove_tt',
        r'§HСнять метку   Alt+R§!\nНа карте нажмите ЛКМ по отмеченной звезде. Исчезнет только её общая метка DTP. Система без метки останется без изменений.\nВернуть можно кнопкой «Отмена» или через Alt+T.',
        r'§HUnmark   Alt+R§!\nLeft-click a marked system on the galaxy map. Clears only that shared mark. Unmarked systems stay unchanged.\nUse Undo or Alt+T to restore it.',
        r'§H取消标记   Alt+R§!\n在星图上左键点击已标记的星系。仅移除该星系的共享标记。未标记的星系不受影响。\n使用撤销按钮或 Alt+T 可恢复标记。')
    loc.update(DTP_PICK_SENSOR=loc['dtp_pick_fleet'],DTP_PICK_SENSOR_DESC=loc['dtp_pick_start_tt'],DTP_MapPointer=loc['dtp_pick_fleet'])
    write_strings(m,'dtp_map_pick',loc)
    map_tip=(r'Для выбора звезды на карте нажмите «Прицел» слева от «Меток». Выберите «Прицел DTP», нажмите Alt+T и щёлкните по звезде.',
             r'To target a star on the map, use Map tool to the left of Marks. Select DTP Pointer, press Alt+T and click the star.',
             r'要在星图上直接选择恒星，请点击标记面板左侧的“星图标记”。选中 DTP 标记器，按 Alt+T 后左键点击恒星。')
    for folder in (m/'localisation').iterdir():
        seen=0;hints=0
        for f in folder.glob('*.yml'):
            s=rd(f)
            t,n=re.subn(r'(?m)^( (?:dtp_q_launch_tt|dtp_u_drag_tt|dqisskb8):0 ".*)"$',lambda q:q[1]+'\\n'+map_tip[langidx(folder)]+'"',s)
            if n:save(f,t);s=t;hints+=n
            if ' dqoi186k:0 ' in s:
                s,n=re.subn(r'(?m)^( dqoi186k:0 [^\n]*?)12\.5\.0',r'\g<1>12.6.0',s)
                seen+=n
                save(f,s)
        assert seen==1 and hints==3,(folder,seen,hints)
    return len(loc)

def apply(mods):
    m=mods[0]
    assert not (m/'common/scripted_actions/dtp_map_pick.txt').exists(),'Start from clean 12.5.0'
    design(m);guards(m);actions(m)
    for mod in mods:
        hud(mod)
        for f in [mod/'descriptor.mod',mod.parent/(mod.name+'.mod'),mod/'README.txt']:
            if f.is_file():save(f,rd(f).replace('12.5.0','12.6.0'))
    n=language(m)
    print(m,'12.6.0 | map targeting |',n,'localisation keys')
if __name__=='__main__':apply([Path(s)for s in sys.argv[1:]])

