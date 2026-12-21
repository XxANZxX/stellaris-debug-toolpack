# -*- coding: utf-8 -*-
"""Final generation stage for DTP Quick Marks, run after gen3 has shortened identifiers.
Usage for a fresh, unpatched generator output
    python3 quick_marks.py <base-mod-dir> [<UIOD-interface-patch-dir>]
The standalone path also upgrades the packaged 12.1.6 runtime. gen3 invokes this
automatically in vanilla and compatibility builds. Python 3.10+ and stdlib only.

Command IDs: 1 toggle, 2 close, 3 main, 4 browse marks, 6 object, 7/8 home/back,
9 refresh, 11..16 filters, 20..29 single, 31..39 pivot, 40/41 page, 42 undo,
50..53 pagination. Cursors use DTP's 16 admin indices. Marks are global.
"""
from pathlib import Path
from textwrap import dedent, indent
import re,sys
if __name__ != '__main__':
    raise ImportError('Run quick_marks.py as a script')
m=Path(sys.argv[1])
ui=Path(sys.argv[2]) if len(sys.argv)>2 else None
ver="12.2.0"
if not (m/'descriptor.mod').is_file(): raise SystemExit('Missing base descriptor')
slots=range(1,17)
rows=range(1,10)
allrows=range(10)
def read(p): return p.read_text(encoding="utf-8")
def write(p,s):
    p.write_text(s,encoding="utf-8",newline='\n')
def once(s,old,new):
    assert s.count(old)==1, (old,s.count(old))
    return s.replace(old,new)
def block(s,key,new):
    a=s.index('\n'+key+' = {')+1
    b=s.index('\n}',a)+2
    return s[:a]+new.strip()+s[b:]
def cat(xs): return '\n'.join(xs)
def tab(x,n=1):return indent(x.strip(),'\t'*n)
def cv(k,v,op='='): return f'check_variable = {{ which = {k} value {op} {v} }}'
def sv(k,v): return f'set_variable = {{ which = {k} value = {v} }}'
def plus(k,v):return f'change_variable = {{ which = {k} value = {v} }}'
def clear(et):
    return f'if = {{ limit = {{ exists = event_target:{et} }} clear_global_event_target = {et} }}'
def chain(pairs):
    return cat(('if' if i==0 else 'else_if')+' = {\n\tlimit = { '+a+' }\n'+tab(b)+'\n}' for i,(a,b) in enumerate(pairs))
def eff(name,body):
    return name+' = {\n\toptimize_memory\n'+tab(dedent(body))+'\n}'
def cmd(i):return cv('dtp_q_cmd',i)
def filt(i):return cv('dtp_q_filter',i)
def call(name,args=''):return f'{name} = '+(f'{{ {args} }}' if args else 'yes')
head=f'# Debug Toolpack {ver} | Quick Marks | Stellaris 4.6.x\n'
# The same mark flag, visibility switch, ships and POIs as in the main mod.
for mod in ([m,ui] if ui else [m]):
    for f in (mod/'descriptor.mod',mod.parent/(mod.name+'.mod')):
        if f.is_file() and 'Debug Toolpack' in read(f):
            write(f,read(f).replace('version="12.1.6"','version="'+ver+'"'))
if ui and (ui/'README.txt').is_file():
    write(ui/'README.txt',read(ui/'README.txt').replace('12.1.6',ver))
def effects_file(definition):
    found=[p for p in (m/'common/scripted_effects').glob('dtp_scripted_effects*.txt') if '\n'+definition+' = {' in read(p)]
    if len(found)!=1: raise RuntimeError(f'Expected one generated definition for {definition}')
    return found[0]
corep=effects_file('dxt1mbj')
if 'set_global_flag = dtp_q_dirty' in read(corep):
    raise SystemExit('Quick Marks already installed. Regenerate the base scripts first.')
core=read(corep)
core=block(core,'dxt1mbj',eff('dxt1mbj','''if = {
    limit = { NOT = { has_star_flag = dtp_marked } }
    set_star_flag = dtp_marked
    set_global_flag = dtp_q_dirty
    dxiknko = yes
    log = "DTP MARK [This.GetName]"
}'''))
# 12.1.6 no longer defines any star-class copies. Remove the orphan else and empty OR.
core=block(core,'dxbwigi',eff('dxbwigi','''dxkxxdc = yes
dx8ptj4 = yes
if = {
    limit = { has_star_flag = dtp_marked }
    remove_star_flag = dtp_marked
    set_global_flag = dtp_q_dirty
    if = {
        limit = { has_global_flag = dtp_graymode }
        set_star_flag = dtp_gray
    }
    else = { remove_star_flag = dtp_gray }
    if = {
        limit = { has_star_flag = dtp_renamed exists = star }
        star = { save_event_target_as = dtp_star }
        set_name = event_target:dtp_star
        remove_star_flag = dtp_renamed
    }
    log = "DTP UNMARK [This.GetName]"
}'''))
core=block(core,'dxuz7pn',eff('dxuz7pn','''if = {
    limit = { has_star_flag = dtp_gray NOT = { has_star_flag = dtp_marked } }
    remove_star_flag = dtp_gray
}'''))
# Preserve both caller contracts. Reuse 30 shared slots so POIs never re-scan the galaxy per admin.
core=block(core,'dtp_mlist',eff('dtp_mlist','from = { dtp_q_sync = yes }'))
core=block(core,'dxt7ub1',eff('dxt7ub1','root = { dtp_q_sync = yes }'))
core=block(core,'dxaa0zv',eff('dxaa0zv','''every_country = {
    limit = { OR = { is_ai = no has_country_flag = dtp_q_undo } }
    if = {
        limit = { has_global_flag = dtp_q_dirty }
        remove_country_flag = dtp_q_undo
        remove_country_flag = dtp_arm_m_tr
        remove_country_flag = dtp_arm_m_free
        remove_country_flag = dtp_arm_m_free2
    }
    if = {
        limit = { is_ai = no OR = { dxvgich = yes has_event_chain = dtp_marks_chain } }
        set_variable = { which = dtp_mcount value = prev.dtp_mcount }
        dxi5lic = yes
    }
}
remove_global_flag = dtp_q_dirty'''))
poi_remove=cat('if = { limit = { has_point_of_interest = { poi = dtp_mk_poi.%d } } remove_point_of_interest = dtp_mk_poi.%d }'%(i,i) for i in range(1,31))
poi_add=cat('if = { limit = { exists = event_target:dtp_ml_%d } create_point_of_interest = { id = dtp_mk_poi.%d name = dtp_mk_poi_name desc = dtp_mk_poi_desc event_chain = dtp_marks_chain location = event_target:dtp_ml_%d } }'%(i,i,i) for i in range(1,31))
core=block(core,'dxi5lic',eff('dxi5lic',poi_remove+'''
if = {
    limit = {
        NOT = { has_country_flag = dtp_poi_off }
        dxvgich = yes
        exists = event_target:dtp_ml_1
    }
    if = {
        limit = { NOT = { has_event_chain = dtp_marks_chain } }
        begin_event_chain = { event_chain = dtp_marks_chain target = this }
    }
'''+tab(poi_add)+'''
}
else_if = {
    limit = { has_event_chain = dtp_marks_chain }
    end_event_chain = dtp_marks_chain
}'''))
write(corep,core.replace('# Debug Toolpack 12.1.6 -',f'# Debug Toolpack {ver} -',1))
fx=[]
def effect(k,b):fx.append(eff('dtp_q_'+k,b))
mlslot=chain([(f'prev = {{ {cv("dtp_mcount",i)} }}',f'save_global_event_target_as = dtp_ml_{i}') for i in range(1,31)])
effect('sync',cat(clear(f'dtp_ml_{i}') for i in range(1,31))+'''
set_variable = { which = dtp_mcount value = 0 }
every_system = {
    limit = { has_star_flag = dtp_marked }
    prev = { change_variable = { which = dtp_mcount value = 1 } }
    if = {
        limit = { prev = { check_variable = { which = dtp_mcount value <= 30 } } }
'''+tab(mlslot,2)+'''
    }
}
dxaa0zv = yes''')
# A lightweight read-only count on first open, without moving POIs or creating journal entries.
effect('count','''set_variable = { which = dtp_mcount value = 0 }
every_system = {
    limit = { has_star_flag = dtp_marked }
    prev = { change_variable = { which = dtp_mcount value = 1 } }
}''')
# Close the palette on the stock main toggle and on any editor entry.
vs=effects_file('dtp_vsync')
write(vs,once(read(vs).replace('# Debug Toolpack 12.1.6 -',f'# Debug Toolpack {ver} -',1),'dtp_vsync = {\n\toptimize_memory','''dtp_vsync = {
	optimize_memory
	if = {
		limit = {
			has_country_flag = dtp_q_open
			OR = { has_country_flag = dtp_open has_country_flag = dtp_pe_open has_country_flag = dtp_ed_open }
		}
		remove_country_flag = dtp_q_open
	}'''))
trigs=[]
def trig(k,b):trigs.append(eff('dtp_q_'+k,b))
trig('access','''is_ai = no
OR = { has_country_flag = dtp_host has_country_flag = dtp_perm_planet }
NOT = { has_country_flag = dtp_ed_open }
NOT = { has_country_flag = dtp_pe_open }''')
trig('visible','''from = {
    has_country_flag = dtp_q_open
    NOT = { has_country_flag = dtp_open }
    dtp_q_access = yes
}''')
trig('row','''from = {
    has_country_flag = dtp_q_open
    check_variable = { which = dtp_pidx value = $P$ }
    NOT = { has_country_flag = dtp_open }
    dtp_q_access = yes
}
exists = event_target:dtp_q_$P$_$R$''')
trig('ctx','''OR = {
    is_scope_type = planet
    is_scope_type = starbase
    is_scope_type = ship
    is_scope_type = fleet
}
exists = solar_system
from = { dtp_q_access = yes }''')
trig('match','''OR = {
    root = { check_variable = { which = dtp_q_filter value = 5 } }
    AND = {
        root = { check_variable = { which = dtp_q_filter value = 2 } }
        exists = owner
        owner = { is_same_value = root }
    }
    AND = {
        root = { check_variable = { which = dtp_q_filter value = 3 } }
        exists = owner
        exists = event_target:dtp_q_empire
        owner = { is_same_value = event_target:dtp_q_empire }
    }
    AND = {
        root = { check_variable = { which = dtp_q_filter value = 4 } }
        NOT = { exists = owner }
    }
    AND = {
        root = { check_variable = { which = dtp_q_filter value = 6 } }
        has_star_flag = dtp_marked
    }
}''')
# All commands go through a single immediate country event (root is always the player).
# Read the current user's global row slots into event-local aliases, never into another user's cursor.
def get(e,k):return 'if = { limit = { exists = event_target:'+e+' } event_target:'+e+' = { save_event_target_as = '+k+' } }'
effect('load',cat([get('dtp_q_$P$_'+str(r),'dtp_q_row_'+str(r)) for r in allrows]+[get('dtp_q_back_$P$','dtp_q_old'),get('dtp_tc_$P$','dtp_q_empire').replace('save_event_target_as','save_global_event_target_as')]))
def indexed(name):
    return chain([(cv('dtp_pidx',i),call('dtp_q_'+name,'P = '+str(i))) for i in slots])
effect('load_player',indexed('load'))
# Anchor and rows are written only after list construction. No mutation while iterating old rows.
def put(alias,global_name):
    return clear(global_name)+'\nif = { limit = { exists = event_target:'+alias+' } event_target:'+alias+' = { save_global_event_target_as = '+global_name+' } }'
effect('store','''if = {
    limit = { exists = event_target:dtp_q_dest }
    if = {
        limit = {
            exists = event_target:dtp_q_row_0
            event_target:dtp_q_row_0 = { NOT = { is_same_value = event_target:dtp_q_dest } }
        }
'''+tab(put('dtp_q_row_0','dtp_q_back_$P$'),2)+'''
    }
'''+tab(put('dtp_q_dest','dtp_q_$P$_0'))+'''
}
'''+cat(put(f'dtp_q_new_{r}',f'dtp_q_$P$_{r}') for r in rows))
effect('store_player',indexed('store'))
effect('visit','''root = {
    change_variable = { which = dtp_q_total value = 1 }
    change_variable = { which = dtp_q_relative value = 1 }
}
if = {
    limit = {
        root = {
            check_variable = { which = dtp_q_relative value > 0 }
            check_variable = { which = dtp_q_relative value <= 9 }
        }
    }
'''+tab(chain([(f'root = {{ {cv("dtp_q_relative",r)} }}',f'save_global_event_target_as = dtp_q_new_{r}') for r in rows]))+'''
}''')
effect('list','''set_variable = { which = dtp_q_total value = 0 }
set_variable = { which = dtp_q_relative value = 0 }
subtract_variable = { which = dtp_q_relative value = dtp_q_skip }
if = {
    limit = { check_variable = { which = dtp_q_filter value = 1 } }
    if = {
        limit = { exists = event_target:dtp_q_dest }
        event_target:dtp_q_dest = { every_neighbor_system = { dtp_q_visit = yes } }
    }
    else_if = {
        limit = { exists = event_target:dtp_q_row_0 }
        event_target:dtp_q_row_0 = { every_neighbor_system = { dtp_q_visit = yes } }
    }
}
else = {
    every_system = {
        limit = { dtp_q_match = yes }
        dtp_q_visit = yes
    }
}
set_variable = { which = dtp_q_more value = dtp_q_relative }
subtract_variable = { which = dtp_q_more value = 9 }
set_variable = { which = dtp_q_first value = dtp_q_skip }
change_variable = { which = dtp_q_first value = 1 }
set_variable = { which = dtp_q_last value = dtp_q_total }
if = {
    limit = { check_variable = { which = dtp_q_more value > 0 } }
    set_variable = { which = dtp_q_last value = dtp_q_skip }
    change_variable = { which = dtp_q_last value = 9 }
}
if = {
    limit = { check_variable = { which = dtp_q_total value = 0 } }
    set_variable = { which = dtp_q_first value = 0 }
}''')
effect('refresh','''dtp_q_list = yes
# If the previous last page vanished, it yielded no targets, so there is nothing stale to overwrite.
if = {
    limit = {
        check_variable = { which = dtp_q_skip value > 0 }
        check_variable = { which = dtp_q_relative value <= 0 }
    }
    set_variable = { which = dtp_q_skip value = 0 }
    dtp_q_list = yes
}
dtp_q_store_player = yes
'''+cat(clear(f'dtp_q_new_{r}') for r in rows))
effect('next','''if = {
    limit = { check_variable = { which = dtp_q_filter value = 6 } }
    # Keep a stable snapshot until a deliberate page change. Skip only surviving marks.
'''+tab(cat(f'if = {{ limit = {{ exists = event_target:dtp_q_row_{r} event_target:dtp_q_row_{r} = {{ has_star_flag = dtp_marked }} }} {plus("dtp_q_skip",1)} }}' for r in rows))+'''
}
else = { change_variable = { which = dtp_q_skip value = 9 } }''')

# Record only systems whose state actually changed. Any subsequent change from
# the old controls, the ship or another user invalidates the previous undo via sync.
effect('forget',cat(clear(f'dtp_q_was_{r}') for r in allrows))
effect('change','''if = {
    limit = {
        exists = event_target:dtp_q_row_$R$
        event_target:dtp_q_row_$R$ = {
            OR = {
                AND = { NOT = { has_star_flag = dtp_marked } root = { NOT = { check_variable = { which = dtp_q_cmd value = 41 } } } }
                AND = { has_star_flag = dtp_marked root = { NOT = { check_variable = { which = dtp_q_cmd value = 40 } } } }
            }
        }
    }
    if = {
        limit = { check_variable = { which = dtp_q_changed value = 0 } }
        dtp_q_forget = yes
    }
    event_target:dtp_q_row_$R$ = {
        save_global_event_target_as = dtp_q_was_$R$
        if = {
            limit = { has_star_flag = dtp_marked }
            dxbwigi = yes
            root = { set_variable = { which = dtp_q_sign value = -1 } }
        }
        else = {
            dxt1mbj = yes
            root = { set_variable = { which = dtp_q_sign value = 1 } }
        }
    }
    change_variable = { which = dtp_q_changed value = 1 }
}''')
effect('reverse','''if = {
    limit = { exists = event_target:dtp_q_was_$R$ }
    event_target:dtp_q_was_$R$ = {
        if = {
            limit = {
                root = { check_variable = { which = dtp_q_sign value = 1 } }
                has_star_flag = dtp_marked
            }
            dxbwigi = yes
            root = { change_variable = { which = dtp_q_changed value = 1 } }
        }
        else_if = {
            limit = {
                root = { check_variable = { which = dtp_q_sign value = -1 } }
                NOT = { has_star_flag = dtp_marked }
            }
            dxt1mbj = yes
            root = { change_variable = { which = dtp_q_changed value = 1 } }
        }
    }
    clear_global_event_target = dtp_q_was_$R$
}''')
effect('edit',sv('dtp_q_changed',0)+'\n'+chain([
    (cmd(42)+ ' has_country_flag = dtp_q_undo NOT = { has_global_flag = dtp_q_dirty }',
        cat(f'dtp_q_reverse = {{ R = {r} }}' for r in allrows)+'\nremove_country_flag = dtp_q_undo'),
    ('OR = { '+cmd(40)+' '+cmd(41)+' }',
        cat(f'dtp_q_change = {{ R = {r} }}' for r in rows))]+
    [(cmd(20+r),f'dtp_q_change = {{ R = {r} }}') for r in allrows])+'''
if = {
    limit = { check_variable = { which = dtp_q_changed value > 0 } }
    dtp_q_sync = yes
    if = {
        limit = { NOT = { check_variable = { which = dtp_q_cmd value = 42 } } }
        set_country_flag = dtp_q_undo
        set_variable = { which = dtp_q_saved value = dtp_q_changed }
    }
    set_variable = { which = dtp_rc value = 36 }
    set_variable = { which = dtp_rr value = 1 }
    log = "DTP QUICK [This.GetName] cmd=[This.dtp_q_cmd] changed=[This.dtp_q_changed] total=[This.dtp_mcount]"
}''')
effect('home','''if = {
    limit = { exists = capital_scope }
    capital_scope = {
        solar_system = { save_event_target_as = dtp_q_dest }
    }
}''')
effect('begin','''remove_country_flag = dtp_open
set_country_flag = dtp_q_open
if = {
    limit = { NOT = { is_variable_set = dtp_q_filter } }
    set_variable = { which = dtp_q_filter value = 1 }
    set_variable = { which = dtp_q_skip value = 0 }
}
if = {
    limit = {
        NOT = { exists = event_target:dtp_q_row_0 }
        NOT = { check_variable = { which = dtp_q_cmd value = 6 } }
    }
    dtp_q_home = yes
    if = {
        limit = { NOT = { exists = event_target:dtp_q_dest } }
        set_variable = { which = dtp_q_filter value = 5 }
    }
}
if = {
    limit = { check_variable = { which = dtp_q_cmd value = 4 } }
    set_variable = { which = dtp_q_filter value = 6 }
    set_variable = { which = dtp_q_skip value = 0 }
}
else_if = {
    limit = { check_variable = { which = dtp_q_cmd value = 6 } exists = event_target:dtp_q_pick }
    event_target:dtp_q_pick = { save_event_target_as = dtp_q_dest }
    set_variable = { which = dtp_q_filter value = 1 }
    set_variable = { which = dtp_q_skip value = 0 }
}
dtp_q_count = yes
dtp_q_refresh = yes''')
def near(code):return code+'\n'+sv('dtp_q_filter',1)+'\n'+sv('dtp_q_skip',0)
def prev(n):return f'''subtract_variable = {{ which = dtp_q_skip value = {n} }}
if = {{ limit = {{ check_variable = {{ which = dtp_q_skip value < 0 }} }} {sv("dtp_q_skip",0)} }}'''
seek=[
    (cmd(7),near('dtp_q_home = yes')),
    (cmd(8)+' exists = event_target:dtp_q_old',near('event_target:dtp_q_old = { save_event_target_as = dtp_q_dest }')),
    (cmd(50),prev(9)),(cmd(51)+' '+cv('dtp_q_more',0,'>'),'dtp_q_next = yes'),
    (cmd(52),prev(90)),(cmd(53)+' '+cv('dtp_q_more',81,'>'),plus('dtp_q_skip',90))
]+[(cmd(i+10),sv('dtp_q_filter',i)+'\n'+sv('dtp_q_skip',0)) for i in range(1,7)]+[
    (cmd(r+30)+f' exists = event_target:dtp_q_row_{r}',near(f'event_target:dtp_q_row_{r} = {{ save_event_target_as = dtp_q_dest }}')) for r in rows]
effect('seek',chain(seek)+'\ndtp_q_refresh = yes')
# Same right is tested for visibility, click, and event execution, including the shortcut path.
dispatch='''dxxohrp = yes
dxgtkrc = yes
dtp_q_load_player = yes
if = {
    limit = {
        check_variable = { which = dtp_q_cmd value = 1 }
        has_country_flag = dtp_q_open
        NOT = { has_country_flag = dtp_open }
    }
    remove_country_flag = dtp_q_open
}
else_if = {
    limit = { check_variable = { which = dtp_q_cmd value = 2 } }
    remove_country_flag = dtp_q_open
}
else_if = {
    limit = { check_variable = { which = dtp_q_cmd value = 3 } has_country_flag = dtp_q_open }
    remove_country_flag = dtp_q_open
    set_country_flag = dtp_open
    set_variable = { which = dtp_tab value = 1 }
    set_variable = { which = dtp_spage value = 0 }
    dtp_q_sync = yes
    dtp_vsync = yes
}
else_if = {
    limit = {
        OR = {
            check_variable = { which = dtp_q_cmd value = 1 }
            check_variable = { which = dtp_q_cmd value = 4 }
            check_variable = { which = dtp_q_cmd value = 6 }
        }
    }
    dtp_q_begin = yes
}
else_if = {
    limit = { has_country_flag = dtp_q_open NOT = { has_country_flag = dtp_open } }
    if = {
        limit = {
            OR = {
                AND = { check_variable = { which = dtp_q_cmd value >= 20 } check_variable = { which = dtp_q_cmd value <= 29 } }
                AND = { check_variable = { which = dtp_q_cmd value >= 40 } check_variable = { which = dtp_q_cmd value <= 42 } }
            }
        }
        dtp_q_edit = yes
    }
    else = { dtp_q_seek = yes }
}
if = { limit = { exists = event_target:dtp_q_empire } clear_global_event_target = dtp_q_empire }
set_variable = { which = dtp_q_cmd value = 0 }'''
effect('send','''if = {
    limit = { from = { dtp_q_access = yes } }
    dtp_disarm = yes
    from = {
        set_variable = { which = dtp_q_cmd value = $C$ }
        country_event = { id = dtpq.1 }
    }
}''')
write(m/'events/dtp_quick_marks.txt',head+'''namespace = dtpq
country_event = {
    id = dtpq.1
    hide_window = yes
    is_triggered_only = yes
    trigger = { dtp_q_access = yes }
    immediate = {
'''+tab(dispatch,2)+'''
    }
}
''')
write(m/'common/scripted_effects/dtp_quick_marks.txt',head+'\n\n'.join(fx)+'\n')
# Hotkeys in the tooltip only refer to visible rows or the current anchor. Do not write to stars.
maps=[]
for r in allrows:
    choices=cat('AND = { from = { '+cv('dtp_pidx',p)+' } exists = event_target:dtp_q_%d_%d is_same_value = event_target:dtp_q_%d_%d }'%(p,r,p,r) for p in slots)
    trig(f'hint_{r}','dtp_q_visible = yes\n'+('NOT = { dtp_q_hint_0 = yes }\n' if r else '')+'OR = {\n'+tab(choices)+'\n}')
    maps.append('dtp_q_key_%d = {\n\tcustom_tooltip = {\n\t\tsuccess_text = dtp_q_map_%d\n\t\tdtp_q_hint_%d = yes\n\t}\n}'%(r,r,r))
tipfile=m/'common/system_tooltips/dtp_system_tooltips.txt'
write(tipfile,read(tipfile).replace('# Debug Toolpack 12.1.6 -',f'# Debug Toolpack {ver} -',1)+'\n'+head+'\n'.join(maps)+'\n')
write(m/'common/scripted_triggers/dtp_quick_marks.txt',head+'\n\n'.join(trigs)+'\n')

# GUI elements share DTP's 3-frame tiled sprites, text metrics and parent drag handle.
L={}; replace={}; buttons={}; hud=[]; extra=[]
def loc(k,ru,en):
    k='dtp_q_'+k
    assert k not in L or L[k]==(ru,en)
    L[k]=(ru,en)
    return k
def old(k,ru,en):replace[k]=(ru,en)
def button(n,cond='dtp_q_visible = yes',command=None,also='',allow='always = yes',custom=None):
    k='dtp_q_'+n
    assert k not in buttons,k
    cond=(cond+' '+also).strip()
    if custom is not None: act=custom
    elif command is None: act=''
    else:act='dtp_q_send = { C = '+str(command)+' }'
    if act:
        act='hidden_effect = { '+act+' }'
    buttons[k]=k+' = {\n\tpotential = { '+cond+' }\n\tallow = { '+allow+' }\n\teffect = { '+act+' }\n}'
    return k
def el(n,x,y,w,h,style,b,txt=None,tt=None,key=None,align=None,font="cg_16b",dec=False):
    a=[f'name="dtp_q_{n}"',f'position={{x={x} y={y}}}',f'size={{x={w} y={h}}}',f'quadTextureSprite="GFX_dtp_{style}"',f'effect="{b}"']
    if txt:a += [f'font="{font}"',f'buttonText="{txt}"']
    if tt:a.append(f'tooltipText="{tt}"')
    if key:a.append(f'shortcut="{key}"')
    if align:a.append('format='+align)
    if dec:a.append('alwaysTransparent=yes')
    elif style not in ['label','panel','band','group','card','divider','accent']:a.append('clicksound=interface')
    return 'effectbuttonType={'+' '.join(a)+'}'
def here(n,x,y,w,h,*args,**kwargs):hud.append(el(n,x-210,y+56,w,h,*args,**kwargs))
def fc(cond):return 'from = { '+cond+' }'
def neg(cond):return 'NOT = { '+cond+' }'
def addbutton(n,x,y,w,h,style,c,ru,en,tru,ten,extra='',allow='always = yes',key=None):
    here(n,x,y,w,h,style,button(n,command=c,also=extra,allow=allow),loc(n,ru,en),loc(n+'_tt',tru,ten),key=key)
def need(k,rule):
    return 'custom_tooltip = { fail_text = '+k+' '+rule+' }'
access='from = { dtp_q_access = yes }'
big=access+' from = { has_country_flag = dtp_open check_variable = { which = dtp_tab value = 1 } }'
launchtip=loc('launch_tt',r'§YМетки систем   Alt+K§!\nНажмите на название, чтобы поставить или снять метку. Кнопка «Соседи» покажет следующий участок карты. Метки общие для всех ведущих.',r'§YSystem marks   Alt+K§!\nClick a name to toggle its mark. Use Neighbors to follow a hyperlane. All admins share the marks.')
label=loc('launch','   Метки','   Marks')
for on in [False,True]:
    n='launch'+str(int(on))
    test=fc('has_country_flag = dtp_q_open NOT = { has_country_flag = dtp_open }')
    hud.append(el(n,-116,8,112,36,'ib_on_mark' if on else 'ib_n_mark',button(n,access,1,test if on else neg(test)),label,launchtip))
hud.append(el('shortcut',-3,8,1,1,'label',button('shortcut',access,1),key='alt+k'))
extra.append(el('big',-79,111,276,30,'ib_go_map',button('big',big,1),loc('big','Быстрые метки    Alt+K','Quick marks    Alt+K'),launchtip))
extra.append(el('full',-668,412,272,30,'ib_go_map',button('full',big+' from = { NOT = { check_variable = { which = dtp_spage value = 1 } } }',4),loc('full','Все отметки по страницам','Browse all marks'),loc('full_tt','Показать весь список отметок. Нажмите на имя, чтобы убрать метку.','Browse every marked system. Click a name to remove its mark.')))
# An object window provides an unambiguous scope even while the galaxy map is in view.
guard={'planet':'is_scope_type = planet','fleet':'OR = { is_scope_type = fleet is_scope_type = ship }','starbase':'OR = { is_scope_type = starbase is_scope_type = ship is_scope_type = fleet }'}
buddy={k:button('ctx_'+k,'dtp_q_ctx = yes '+scope,custom='''if = { limit = { dtp_q_ctx = yes '''+scope+''' } solar_system = { save_global_event_target_as = dtp_q_pick } dtp_q_send = { C = 6 } clear_global_event_target = dtp_q_pick }''') for k,scope in guard.items()}
ctxt=loc('context','Соседи   Alt+N','Nearby   Alt+N')
ctip=loc('context_tt',r'§Y[This.System.GetName]§!\nОткрыть панель вокруг этой системы. Здесь можно отметить её и соседей, оставаясь на карте галактики.',r'§Y[This.System.GetName]§!\nOpen the panel around this system. Mark it or its neighbors from the galaxy map.')
show=button('show')
here('panel',0,0,420,574,'panel',show)
here('accent',14,14,3,18,'accent',show,dec=True)
here('title',23,6,170,34,'label',show,loc('title','§YМетки систем§!','§YSystem marks§!'),font='malgun_goth_24',align='left',dec=True)
here('counter',190,10,110,26,'label',show,loc('counter','Всего  §Y[From.dtp_mcount]§!','Marked  §Y[From.dtp_mcount]§!'),loc('counter_tt','Общее число отметок на карте. Красные метки видят все игроки, если их показ включён в DTP.','Total marks on the map. All players can see red labels if they are enabled in DTP.'))
addbutton('advanced',303,9,65,28,'btn',3,'DTP','DTP','Перейти в раздел «Системы». Здесь доступны передача систем и видимость красных меток.','Open Systems in the main panel for transfers and map label settings.')
addbutton('close',374,9,32,28,'btn_key',2,'X','X','Закрыть панель. Метки сохранятся.','Close this panel and keep the marks.')
tabs=[
(76,'Рядом','Nearby','Системы в одном прыжке от верхней строки. Нажмите ещё раз, чтобы обновить список.','Show systems one jump from the top row. Click again to refresh.'),
(56,'Мои','Mine','Системы вашей державы.','Systems owned by your empire.'),
(40,'A','A','Системы державы A. Выберите A в основном окне DTP.','Systems owned by target A. Choose A in the main DTP window.'),
(76,'Ничьи','Unowned','Системы без владельца во всей галактике.','Unowned systems across the galaxy.'),
(50,'Все','All','Все системы в порядке игры, включая неизведанные. Разведка и границы не меняются.','Every system in game order, including unexplored ones. Does not change survey data or borders.'),
(74,'Метки','Marked','Только отмеченные системы. После снятия метки строка останется на месте до смены страницы. Нажмите фильтр ещё раз, чтобы обновить список.','Marked systems only. Removed marks stay on this page until you turn the page or refresh the filter.')]
x=14
for i,(w,ru,en,tru,ten) in enumerate(tabs,1):
    for on in (False,True):
        n='tab%d_%d'%(i,on)
        here(n,x,44,w,31,'tab_on' if on else 'tab',button(n,command=10+i,also=fc(filt(i) if on else neg(filt(i)))),loc(f'tab{i}',ru,en),loc(f'tab{i}_tt',tru,ten))
    x+=w+4
assert x==410
# Anchor at row zero. Mark buttons have disjoint states for owned / unowned and marked / unmarked.
back_ok='OR = { '+ ' '.join('AND = { '+fc(cv('dtp_pidx',i))+f' exists = event_target:dtp_q_back_{i} }}' for i in slots)+' }'
addbutton('back',248,82,73,34,'btn',8,'Назад','Back','Вернуться к предыдущему центру. Метки останутся.','Return to the previous center without changing any marks.',allow=need(loc('need_back','Сначала выберите «Соседи» у любой строки.','Choose Neighbors on a row first.'),back_ok))
addbutton('home',326,82,80,34,'btn',7,'Столица','Capital','Ваша столица и её соседи.','Your capital and its neighbors.',allow=need(loc('need_cap','У вашей державы нет столицы.','Your empire has no capital.'),fc('exists = capital_scope')))
here('nohome',14,82,229,34,'label',button('nohome',also=neg('OR = { '+' '.join('AND = { '+fc(cv('dtp_pidx',i))+f' exists = event_target:dtp_q_{i}_0 }}' for i in slots)+' }')),loc('nohome','Выберите «Соседи» в списке','Choose Neighbors in the list'))
here('hint',14,120,392,22,'label',show,loc('hint','§G+§! Поставить    §Y-§! Снять     §gИмя или Alt + цифра§!','§G+§! Mark    §Y-§! Unmark     §gClick a name or press Alt + digit§!'),dec=True)
here('sep',14,145,392,2,'divider',show,dec=True)
for r in allrows:
    y=82 if r==0 else 152+(r-1)*36
    loc('map_'+str(r),f'§YAlt+{r}§!   Поставить или снять метку DTP',f'§YAlt+{r}§!   Toggle DTP mark')
    if r:
        here(f'near{r}',308,y,98,32,'btn',button(f'near{r}',command=30+r,also=fc(cv('dtp_q_relative',r,'>='))),loc('near','Соседи »','Neighbors >'),loc('near_tt','Показать соседей этой системы. Она перейдёт в верхнюю строку с клавишей Alt+0. Метки не изменятся.','Show this system at the top with Alt+0 and list its neighbors. Does not change marks.'))
    shown='OR = { '+' '.join('AND = { '+fc(cv('dtp_pidx',p))+f' exists = event_target:dtp_q_{p}_{r} }}' for p in slots)+' }'
    here('hot'+str(r),12,y,1,1,'label',button('hot'+str(r),command=20+r,also=shown),key='alt+'+str(r))
    for p in slots:
        a=f'dtp_q_{p}_{r}'
        exists=f'dtp_q_row = {{ P = {p} R = {r} }}'
        for marked in (0,1):
            for owned in (0,1):
                n=f'r{p}_{r}_{marked}{owned}'
                st='has_star_flag = dtp_marked'
                ow='exists = owner'
                cond=f'event_target:{a} = {{ '+(st if marked else neg(st))+' '+(ow if owned else neg(ow))+' }'
                b=button(n,exists,20+r,cond)
                sign='§Y-§!' if marked else '§G+§!'
                main=f'    §Y{r}§!     {sign}   [{a}.GetName]'
                ru=en=main
                if not owned and r:
                    ru+='   §gничья§!'
                    en+='   §gunowned§!'
                owner=f'[{a}.Owner.GetRealName]' if owned else None
                r_op='Снять метку' if marked else 'Отметить'
                e_op='Unmark' if marked else 'Mark'
                top_ru='Центр   ' if not r else ''
                top_en='Center   ' if not r else ''
                tip=loc(n+'_t',top_ru+f'§Y[{a}.GetName]§!\\n'+(owner or 'Нет владельца')+f'\\n§GAlt+{r}§!   {r_op}',top_en+f'§Y[{a}.GetName]§!\\n'+(owner or 'Unowned')+f'\\n§GAlt+{r}§!   {e_op}')
                here(n,14,y,229 if not r else 289,34 if not r else 32,'btn_on' if marked else ('btn_go' if not r else 'btn'),b,loc(n,ru,en),tip,None,'left')
for i,(ru,en) in enumerate([('У этой системы нет соседей','No neighboring systems'),('У вас нет систем','You have no systems'),('У державы A нет систем','No systems for A'),('Ничьих систем нет','No unowned systems'),('Системы не найдены','No systems found'),('Пока нет отметок','No marks yet')],1):
    nm='empty'+str(i)
    b=button(nm,also=fc(filt(i)+' '+cv('dtp_q_total',0)))
    here(nm,14,154,392,29,'label',b,loc(nm,'§Y'+ru+'§!','§Y'+en+'§!'),dec=True)
    here(nm+'_tip',14,187,392,23,'label',b,loc('empty','Откройте «Все» или выберите другой фильтр.','Select All or choose a different filter.'),dec=True)
here('footline',14,477,392,2,'divider',show,dec=True)
for name,x,w,c,t,rus,eng,rule in [
    ('fastprev',14,50,52,'-10','Назад на 10 страниц или в начало.','Back 10 pages, stopping at the first page.',cv('dtp_q_skip',9,'>')),
    ('prev',68,46,50,'<','Предыдущая страница.','Previous page.',cv('dtp_q_skip',0,'>')),
    ('next',306,46,51,'>','Следующая страница.','Next page.',cv('dtp_q_more',0,'>')),
    ('fastnext',356,50,53,'+10','Вперёд на 10 страниц.','Skip ahead 10 pages.',cv('dtp_q_more',81,'>'))]:
    addbutton(name,x,486,w,32,'btn_key',c,t,t,rus,eng,allow=need(loc('edge','В этом направлении больше нет страниц для такого шага.','No such page in this direction.'),fc(rule)))
addbutton('range',119,486,182,32,'btn',9,'[From.dtp_q_first]-[From.dtp_q_last]  из  [From.dtp_q_total]','[From.dtp_q_first]-[From.dtp_q_last]  of  [From.dtp_q_total]','Обновить эту страницу. Числа показывают диапазон при последнем обновлении.','Refresh this page. The range is from the last refresh.')
notempty=need(loc('needrows','На странице нет систем.','No systems on this page.'),fc(cv('dtp_q_relative',0,'>')))
addbutton('add',14,526,128,34,'btn_go',40,'+ Страница','+ Page','Отметить только системы в строках 1–9. Центр тоже получит метку, если он есть в этом списке.','Mark the systems in rows 1-9. This includes the center if it is also in the list.',allow=notempty)
addbutton('remove',147,526,128,34,'btn_warn',41,'- Страница','- Page','Снять метки только с систем в строках 1–9. Это коснётся и центра, если он есть в этом списке.','Unmark the systems in rows 1-9. This includes the center if it is also in the list.',allow=notempty)
undo=fc('has_country_flag = dtp_q_undo')+' NOT = { has_global_flag = dtp_q_dirty }'
addbutton('undo',280,526,126,34,'btn',42,'Отмена  ([From.dtp_q_saved])','Undo  ([From.dtp_q_saved])','Вернуть только метки, изменённые последним нажатием в этой панели. Любое следующее изменение общего набора меток отменяет эту возможность.','Revert only the marks changed by your last panel action. Any later change to the shared selection cancels undo.',extra=undo)
here('no_undo',280,526,126,34,'btn',button('no_undo',also=neg('AND = { '+undo+' }'),allow=need(loc('no_undo_tt','Нет последнего действия для отмены.','There is no action to undo.'),'always = no')),loc('no_undo','Отмена','Undo'))

# Shrink the palette over the galaxy when few systems are listed. All elements share the same root.
def compact(elements):
    for line in elements:
        name=re.search(r'name="dtp_q_([^"]+)"',line)[1]
        y=int(re.search(r'position=\{x=-?\d+ y=(-?\d+)',line)[1])
        if name!='panel' and y<56+477:
            yield line
            continue
        for n in range(2,10):
            delta=36*(9-n)
            cond=fc(cv('dtp_q_relative',n,'<=' if n==2 else '>=' if n==9 else '='))
            orig=re.search(r'effect="([^"]+)"',line)[1]
            new=f'dtp_q_{name}_h{n}'
            buttons[new]=buttons[orig].replace(orig+' = {',new+' = {',1).replace('potential = { dtp_q_visible = yes ','potential = { dtp_q_visible = yes '+cond+' ',1)
            g=line.replace('name="dtp_q_'+name+'"','name="'+new+'"').replace('effect="'+orig+'"','effect="'+new+'"')
            if name=='panel':
                g=g.replace('size={x=420 y=574}',f'size={{x=420 y={574-delta}}}')
            else:
                g=g.replace(f' y={y}}}',f' y={y-delta}}}',1)
            yield g
hud=list(compact(hud))
refs={re.search(r'effect="([^"]+)"',line)[1] for line in hud+extra}|set(buddy.values())
buttons={k:v for k,v in buttons.items() if k in refs}
# Avoid giant files in button_effects, matching the sizes used in v12.1.6.
chunks=['']
for k,v in buttons.items():
    if len(chunks[-1])+len(v)>95000: chunks.append('')
    chunks[-1]+=v+'\n\n'
for old_part in (m/'common/button_effects').glob('dtp_quick_marks_*.txt'):
    if old_part.stem.rsplit('_',1)[-1].isdigit() and 'Quick Marks' in read(old_part)[:90]:
        old_part.unlink()
for i,data in enumerate(chunks,1):write(m/'common/button_effects'/f'dtp_quick_marks_{i:02}.txt',head+data)
def gui_replace(s,key,fn):
    pat='(?m)^effectbuttonType=\\{name="'+key+'".*$'
    s,n=re.subn(pat,lambda match:fn(match.group(0)),s)
    assert n==1,(n,key)
    return s
for md in ([m,ui] if ui else [m]):
    def gui_path(widget):
        found=[f for f in (md/'interface').rglob('*.gui') if ('name = "'+widget+'"') in read(f)]
        if len(found)!=1: raise RuntimeError('Expected exactly one window '+widget)
        return found[0]
    gui=gui_path('dtp_root')
    s=read(gui)
    s=gui_replace(s,'dq5sot7q',lambda line:line+'\n# DTP 12.2 Quick Marks\n'+cat(hud)+'\n# Main toolpack')
    s=gui_replace(s,'dqarafjz',lambda line:line.replace('x=576','x=290')+'\n'+cat(extra))
    s=gui_replace(s,'dqc66j7l',lambda line:line.replace('x=-668 y=412','x=-385 y=415').replace('x=566 y=24','x=284 y=24'))
    for k in ('dqnk8fcv','dq1fh2jj'):
        s=gui_replace(s,k,lambda line:line.replace('size={x=866 y=40}','size={x=866 y=32}'))
    s=gui_replace(s,'dq8nr7k4',lambda line:line.replace('size={x=300 y=24}','size={x=222 y=24}'))
    write(gui,s)
    for window,cap in [('fleet','dqmyd39h'),('starbase','dqaexvjk'),('planet','dqshpnc9')]:
        p=gui_path('dtp_'+window+'_strip')
        s=read(p)
        w=int(re.search(r'name = "dtp_'+window+r'_strip"\s+position = \{[^}]*\}\s+size = \{ width = (\d+)',s)[1])
        def header(line):
            title=re.sub(r'size=\{x=\d+ y=24\}',f'size={{x={w-182} y=24}}',line)
            return title+'\n'+el('ctx_'+window,w-165,2,156,24,'btn_go',buddy[window],ctxt,ctip,'alt+n')
        s=gui_replace(s,cap,header)
        if window=='fleet':
            for k in ['dqf4dtvc','dqfm8x58']:
                s=gui_replace(s,k,lambda line:once(line,' clicksound=interface',' shortcut="alt+m" clicksound=interface'))
        write(p,s)
old('dqbgbuhp','§gЧлены§! §Y[dtp_gc_own.dtp_gc_n]§!  §gСовет§! §Y[dtp_gc_own.dtp_gc_cn]§!','§gMembers§! §Y[dtp_gc_own.dtp_gc_n]§!  §gCouncil§! §Y[dtp_gc_own.dtp_gc_cn]§!')
old('dqoi186k','§g'+ver+'§!','§g'+ver+'§!')
old('dq2ymj6k','Открыть или закрыть DTP. Быстрые метки систем открываются по Alt+K.','Open or close DTP. Use Alt+K for quick system marks.')
old('dqarafjz','§gГрупповые действия и метки§!','§gBulk actions and marks§!')
old('dq1uym1r','§gAlt+K   Метки без входа в систему§!','§gAlt+K   Mark from the galaxy map§!')
old('dqc66j7l','§gВверху первые 10 систем§!','§gFirst 10 systems above§!')
old('dqpio0ez','§gМеток пока нет. Нажмите §!§YAlt+K§!§g и выберите систему в списке. Повторный клик снимет метку.§!','§gNo marks yet. Press §!§YAlt+K§!§g and click a system name. Click it again to unmark.§!')
old('dqspcho5','§gКорабль для отметки маршрута§!','§gShip for marking an entire route§!')
old('dqf4dtvc','Отметить систему   Alt+M','Mark system   Alt+M')
old('dqfm8x58','Снять метку   Alt+M','Unmark system   Alt+M')
old('dqaexvjk','§YDTP§!   [This.GetName]','§YDTP§!   [This.GetName]')
old('dqdzuvf0','Отметить систему   Alt+M','Mark system   Alt+M')
old('dqs9377b','Снять метку   Alt+M','Unmark system   Alt+M')
old('dqsned4b','Проверить метку системы планеты и вернуть её прежнее состояние. Результат см. в game.log.','Test the planet system mark and restore its previous state. See game.log for details.')
old('dtp_mk_poi_desc','Ваша точка интереса у общей метки DTP. Для управления нажмите Alt+K и выберите «Метки».','Your point of interest for a shared DTP mark. Press Alt+K and select Marked to manage it.')
old('dtp_marks_chain_desc','До 30 личных точек интереса для общих отметок. Весь список доступен через Alt+K в разделе «Метки».','Up to 30 personal points of interest for shared marks. For the full list, press Alt+K and select Marked.')
old('dq0l7d19','Навигатор по гиперлиниям','Hyperlane navigator')
old('dq9d8976','Классический навигатор. Чтобы ставить метки одним нажатием на имя, откройте «Быстрые метки» по Alt+K.','Classic navigator. To toggle marks with a click on a system name, use Quick marks with Alt+K.')
old('dq8vop3v','§YОТМЕЧЕННЫЕ СИСТЕМЫ§!  §g(Alt+K открывает быстрые метки)§!','§YMARKED SYSTEMS§!  §g(Alt+K opens Quick marks)§!')
old('dqf7zv2o','Отметить систему станции. Alt+N откроет соседние системы прямо на карте.','Mark the starbase system. Alt+N shows its neighbors on the galaxy map.')
# Preserve the three source languages of the base mod. Other language folders use English.
zh_old={
'dqbgbuhp':'§g成员§! §Y[dtp_gc_own.dtp_gc_n]§!  §g理事会§! §Y[dtp_gc_own.dtp_gc_cn]§!',
'dqoi186k':'§g'+ver+'§!',
'dq2ymj6k':'打开或关闭DTP。按Alt+K快速标记星系。',
'dqarafjz':'§g星系标记和批量操作§!',
'dq1uym1r':'§gAlt+K   在银河地图上标记星系§!',
'dqc66j7l':'§g上方显示前10个星系§!',
'dqpio0ez':'§g暂无标记。按§!§YAlt+K§!§g后点击星系名称。再次点击可取消标记。§!',
'dqspcho5':'§g用标记舰标记整条航线§!',
'dqf4dtvc':'标记星系   Alt+M',
'dqfm8x58':'取消标记   Alt+M',
'dqaexvjk':'§YDTP§!   [This.GetName]',
'dqdzuvf0':'标记星系   Alt+M',
'dqs9377b':'取消标记   Alt+M',
'dqsned4b':'测试星球所在星系的标记并恢复原状。结果见game.log。',
'dtp_mk_poi_desc':'共享标记的个人兴趣点。按Alt+K后选择“已标记”即可管理。',
'dtp_marks_chain_desc':'共享标记最多显示30个个人兴趣点。按Alt+K后选择“已标记”即可查看完整列表。',
'dq0l7d19':'超空间航道导航',
'dq9d8976':'经典导航器。按Alt+K打开快速标记面板，点击星系名称即可切换标记。',
'dq8vop3v':'§Y已标记星系§!  §g（Alt+K打开快速标记面板）§!',
'dqf7zv2o':'标记恒星基地所在星系。按Alt+N在银河地图上查看邻近星系。'}
zh={
'launch_tt':r'§Y星系标记   Alt+K§!\n点击星系名称切换标记。点击“邻近”沿超空间航道查看其他星系。所有管理员共享标记。','launch':'   标记','big':'快速标记    Alt+K','full':'查看所有标记','full_tt':'浏览所有已标记星系。点击名称取消标记。',
'context':'邻近   Alt+N','context_tt':r'§Y[This.System.GetName]§!\n以此星系为中心打开面板，在银河地图上标记它和邻近星系。',
'title':'§Y星系标记§!','counter':'已标记  §Y[From.dtp_mcount]§!','counter_tt':'银河地图上的标记总数。启用红色标签后，所有玩家均可见。','advanced':'DTP','advanced_tt':'在DTP中打开“星系”以转让星系或设置标签。','close':'X','close_tt':'关闭面板并保留标记。',
'tab1':'附近','tab1_tt':'显示与顶部星系相距一跳的星系。再次点击刷新。','tab2':'我的','tab2_tt':'你的帝国拥有的星系。','tab3':'A','tab3_tt':'目标帝国A拥有的星系。请在DTP主窗口中选择A。','tab4':'无主','tab4_tt':'银河系中所有无主星系。','tab5':'全部','tab5_tt':'按游戏顺序列出所有星系，包括未探索星系。不会改变勘探状态或边界。','tab6':'已标记','tab6_tt':'仅列出已标记的星系。取消标记后，该行将保留至翻页或刷新。再次点击筛选按钮即可刷新。',
'need_back':'请先点击一行中的“邻近”。','back':'返回','back_tt':'回到上一个中心，保留所有标记。','need_cap':'你的帝国没有首都。','home':'首都','home_tt':'你的首都星系及邻近星系。','nohome':'请从列表中选择“邻近”','hint':'§G+§! 标记    §Y-§! 取消标记     §g点击名称或按Alt+数字§!','near':'邻近 >','near_tt':'将此星系移至顶行（Alt+0）并列出相邻星系。不改变标记。',
'empty1':'§Y没有相邻星系§!','empty':'请选择“全部”或其他筛选项。','empty2':'§Y你没有星系§!','empty3':'§Y帝国A没有星系§!','empty4':'§Y没有无主星系§!','empty5':'§Y未找到星系§!','empty6':'§Y暂无标记§!',
'edge':'没有可按此步长翻到的页面。','fastprev':'-10','fastprev_tt':'后退10页，最多退回到第一页。','prev':'<','prev_tt':'上一页。','next':'>','next_tt':'下一页。','fastnext':'+10','fastnext_tt':'前进10页。','range':'[From.dtp_q_first]-[From.dtp_q_last]  /  [From.dtp_q_total]','range_tt':'刷新本页。范围为上次刷新时的结果。','needrows':'此页没有星系。',
'add':'+ 本页','add_tt':'标记本页第1至9行的星系。若中心星系也在其中，则一并标记。','remove':'- 本页','remove_tt':'取消本页第1至9行的星系标记。若中心星系也在其中，则一并取消。','undo':'撤销  ([From.dtp_q_saved])','undo_tt':'仅撤销本面板上次操作更改的标记。之后对共享标记的任何变更都会使撤销失效。','no_undo_tt':'没有可以撤销的操作。','no_undo':'撤销'}
def zh_text(key,en):
    k=key.removeprefix('dtp_q_')
    if k.startswith('map_'): return en.replace('Toggle DTP mark','切换DTP标记')
    if re.match(r'r\d+_',k):return en.replace('Center','中心').replace('Unowned','无主').replace('unowned','无主').replace('Unmark','取消标记').replace('Mark','标记')
    return zh[k]
assert zh_old.keys()==replace.keys()


for folder in sorted((m/'localisation').iterdir()):
    lang=folder.name
    idx=int(lang!='russian')
    main=folder/f'dtp_l_{lang}.yml'
    if not main.is_file(): continue
    s=read(main)
    for k,t in replace.items():
        s,count=re.subn(r'(?m)^ '+k+r':0 ".*"$',lambda z:' '+k+':0 "'+(zh_old[k] if lang=='simp_chinese' else t[idx])+'"',s)
        assert count==1,(lang,k,count)
    write(main,s)
    strings=cat(' '+k+':0 "'+(zh_text(k,t[1]) if lang=='simp_chinese' else t[idx])+'"' for k,t in L.items())
    write(folder/f'dtp_quick_marks_l_{lang}.yml','\ufeffl_'+lang+':\n'+strings+'\n')
print(f'{ver}: {len(hud)} panel elements, {len(buttons)} buttons/effects, {len(L)} labels per language, {len(fx)} effects, {len(trigs)} triggers')

