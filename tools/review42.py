#!/usr/bin/env python3
"""DTP 12.4.2 upgrade. Apply once to fresh 12.4.1 files. No third-party dependencies.
python3 -B review42.py dtp_toolpack [dtp_toolpack_uiod]"""
import re,sys,collections
from pathlib import Path
def rd(p):return p.read_text(encoding="utf-8")
def save(p,s):p.write_text(s,encoding="utf-8",newline="\n")
def sub1(s,a,b):
    assert s.count(a)==1,(a[:120],s.count(a))
    return s.replace(a,b)
def block(s,k):return re.search(r'(?ms)^'+k+r' = \{.*?^\}',s)[0]
def cv(n,v,op='='):return 'check_variable = { which = %s value %s %s }'%(n,op,v)
def sv(n,v):return 'set_variable = { which = %s value = %s }'%(n,v)
def pos(l,x=None,w=None):
    if x!=None:l=re.sub('position=\\{x=-?\\d+', 'position={x='+str(x),l)
    if w!=None:l=re.sub('size=\\{x=\\d+', 'size={x='+str(w),l)
    return l
def element(n,x,y,w,h,style,bt='',tt='',fx='',passive=False):
    a='effectbuttonType={name="%s" position={x=%s y=%s} size={x=%s y=%s} quadTextureSprite="GFX_dtp_%s" effect="%s"'%(n,x,y,w,h,style,fx or n)
    if bt:a+=' font="cg_16b" buttonText="'+bt+'"'
    if tt:a+=' tooltipText="'+tt+'"'
    return a+(' alwaysTransparent=yes}' if passive else ' clicksound=interface}')
def langidx(p):return {'russian':0,'simp_chinese':2}.get(p.name,1)
def write_strings(m,prefix,strings):
    for folder in (m/'localisation').iterdir():
        j=langidx(folder)
        f=folder/(prefix+'_l_'+folder.name+'.yml')
        t=rd(f).rstrip() if f.exists() else '\ufeffl_'+folder.name+':'
        for key,vals in strings.items():
            value=vals[j]
            assert '"' not in value and '\n' not in value
            line=' '+key+':0 "'+value+'"'
            pattern=r'(?m)^ '+key+r':0 ".*"$'
            if re.search(pattern,t):t=re.sub(pattern,lambda q:line,t)
            else:t+='\n'+line
        save(f,t+'\n')
slots=range(1,17)
# Map navigation. Preserve the country-specific camera-independent list and its ordinal.
def navigation(m):
    p=m/'common/scripted_effects/dtp_quick_marks.txt'
    t=rd(p)
    # Copy B from this player's slot. Unlike a global alias this expires at event end.
    load=block(t,'dtp_q_load')
    t=sub1(t,load,load[:-1]+'''    if = { limit = { exists = event_target:dtp_rcp_$P$ } event_target:dtp_rcp_$P$ = { save_event_target_as = dtp_q_b } }
}''')
    visit=block(t,'dtp_q_visit')
    t=sub1(t,visit,re.sub(r'(?m)^[ \t]*change_variable = \{ which = dtp_q_total value = 1 \}\n','',visit))
    s=block(t,'dtp_q_list')
    s2=sub1(s,'set_variable = { which = dtp_q_total value = 0 }','''# Only relative is incremented inside the loop. Recover the total once.''')
    s2=sub1(s2,'''        set_variable = { which = dtp_mcount value = dtp_q_total }
        set_country_flag = dtp_u_counted
    }''','''    }
    else_if = {
        limit = { check_variable = { which = dtp_q_filter value = 7 } }
        if = {
            limit = { exists = event_target:dtp_q_b }
            every_system = { limit = { exists = owner owner = { is_same_value = event_target:dtp_q_b } } dtp_q_visit = yes }
        }
    }
    set_variable = { which = dtp_q_total value = dtp_q_relative }
    change_variable = { which = dtp_q_total value = dtp_q_skip }
    if = {
        limit = { check_variable = { which = dtp_q_filter value = 6 } }
        set_variable = { which = dtp_mcount value = dtp_q_total }
        set_country_flag = dtp_u_counted
    }''')
    t=sub1(t,s,s2)
    s=block(t,'dtp_q_seek');u=s
    # Back restores filter AND page, even when the displayed center didn't change.
    start=u.index('\telse_if = {')
    end=u.index('\telse_if = {',start+1)
    u=u[:start]+'''    else_if = {
        limit = { check_variable = { which = dtp_q_cmd value = 8 }
            OR = { exists = event_target:dtp_q_old has_country_flag = dtp_q_empty_back } }
        if = { limit = { exists = event_target:dtp_q_old }
            event_target:dtp_q_old = { save_event_target_as = dtp_q_dest } }
        else = { set_country_flag = dtp_q_drop_center }
        if = {
            limit = { is_variable_set = dtp_q_back_filter }
            set_variable = { which = dtp_q_filter value = dtp_q_back_filter }
            set_variable = { which = dtp_q_skip value = dtp_q_back_skip }
        }
        else = {
            set_variable = { which = dtp_q_filter value = 1 }
            set_variable = { which = dtp_q_skip value = 0 }
        }
    }
    else_if = {
        limit = { check_variable = { which = dtp_q_cmd value = 17 } }
        set_variable = { which = dtp_q_filter value = 7 }
        set_variable = { which = dtp_q_skip value = 0 }
    }
'''+u[end:]
    for k,target in [(54,'dtp_q_empire'),(55,'dtp_q_b')]:
        u=sub1(u,'\n\tdtp_q_refresh = yes',('''
    else_if = {
        limit = { check_variable = { which = dtp_q_cmd value = %d }
            exists = event_target:%s event_target:%s = { exists = capital_scope capital_scope = { exists = solar_system } } }
        event_target:%s = { capital_scope = { solar_system = { save_event_target_as = dtp_q_dest } } }
        set_variable = { which = dtp_q_filter value = 1 }
        set_variable = { which = dtp_q_skip value = 0 }
    }
'''%(k,target,target,target)).rstrip()+'\n\tdtp_q_refresh = yes')
    # +10 should match ten +1 presses even if systems were unmarked in the current snapshot.
    u=sub1(u,'change_variable = { which = dtp_q_skip value = 90 }','dtp_q_next = yes\n        change_variable = { which = dtp_q_skip value = 81 }')
    t=sub1(t,s,u)
    for k in ['dtp_q_begin','dtp_q_seek']:
        s=block(t,k)
        u=sub1(s,'optimize_memory','''optimize_memory
    if = {
        limit = { is_variable_set = dtp_q_filter }
        set_variable = { which = dtp_q_before_filter value = dtp_q_filter }
        set_variable = { which = dtp_q_before_skip value = dtp_q_skip }
    }''')
        # A player with no capital can still return to a filtered list or a chosen center.
        if k=='dtp_q_begin':
            u=sub1(u,'NOT = { exists = event_target:dtp_q_row_0 }','NOT = { exists = event_target:dtp_q_row_0 }\n            check_variable = { which = dtp_q_filter value = 1 }')
        t=sub1(t,s,u)
    s=block(t,'dtp_q_store')
    u=s[:s.index('\tif = {')]+'''    if = {
        limit = {
            OR = { exists = event_target:dtp_q_dest has_country_flag = dtp_q_drop_center }
            is_variable_set = dtp_q_before_filter
            OR = {
                has_country_flag = dtp_q_drop_center
                NOT = { exists = event_target:dtp_q_row_0 }
                NOT = { check_variable = { which = dtp_q_filter value = dtp_q_before_filter } }
                NOT = { check_variable = { which = dtp_q_skip value = dtp_q_before_skip } }
                AND = { exists = event_target:dtp_q_dest exists = event_target:dtp_q_row_0
                    event_target:dtp_q_row_0 = { NOT = { is_same_value = event_target:dtp_q_dest } } }
            }
        }
        set_variable = { which = dtp_q_back_filter value = dtp_q_before_filter }
        set_variable = { which = dtp_q_back_skip value = dtp_q_before_skip }
        if = { limit = { exists = event_target:dtp_q_back_$P$ } clear_global_event_target = dtp_q_back_$P$ }
        if = {
            limit = { exists = event_target:dtp_q_row_0 }
            event_target:dtp_q_row_0 = { save_global_event_target_as = dtp_q_back_$P$ }
            remove_country_flag = dtp_q_empty_back
        }
        else = { set_country_flag = dtp_q_empty_back }
    }
    if = {
        limit = { OR = { exists = event_target:dtp_q_dest has_country_flag = dtp_q_drop_center } }
        remove_country_flag = dtp_q_drop_center
'''+s[s.index('\t\tif = { limit = { exists = event_target:dtp_q_$P$_0 }'):]
    t=sub1(t,s,u)
    # Move one page back after clearing the last page. Do not iterate an empty galaxy twice.
    s=block(t,'dtp_q_refresh')
    u=sub1(s,'set_variable = { which = dtp_q_skip value = 0 }\n\t    dtp_q_list = yes','''if = {
            limit = { check_variable = { which = dtp_q_total value = 0 } }
            set_variable = { which = dtp_q_skip value = 0 }
            set_variable = { which = dtp_q_relative value = 0 }
            set_variable = { which = dtp_q_more value = -9 }
        }
        else = {
            if = {
                limit = { check_variable = { which = dtp_q_relative value > -9 } check_variable = { which = dtp_q_skip value >= 9 } }
                subtract_variable = { which = dtp_q_skip value = 9 }
            }
            else = { set_variable = { which = dtp_q_skip value = 0 } }
            dtp_q_list = yes
        }''')
    t=sub1(t,s,u)
    # A full, synchronized list has its own marker. A read-only count is not a full list.
    s=block(t,'dtp_q_sync')
    t=sub1(t,s,sub1(s,'dxaa0zv = yes','dxaa0zv = yes\n    set_global_flag = dtp_q_slots_ready'))
    e=m/'events/dtp_quick_marks.txt'
    evt=rd(e)
    evt=sub1(evt,'\t\tdtp_q_load_player = yes\n','')
    evt=sub1(evt,'dtp_q_begin = yes','dtp_q_load_player = yes\n            dtp_q_begin = yes')
    evt=sub1(evt,'dtp_q_edit = yes','dtp_q_load_player = yes\n                dtp_q_edit = yes')
    evt=sub1(evt,'else = { dtp_q_seek = yes }','else = { dtp_q_load_player = yes dtp_q_seek = yes }')
    evt=sub1(evt,'dtp_q_sync = yes','''if = {
                limit = {
                    OR = {
                        has_global_flag = dtp_q_dirty
                        NOT = { has_global_flag = dtp_q_slots_ready }
                        NOT = { has_country_flag = dtp_u_counted }
                        AND = { check_variable = { which = dtp_mcount value = 0 } exists = event_target:dtp_ml_1 }
                        AND = {
                            check_variable = { which = dtp_mcount value > 0 }
                            OR = {
                                NOT = { exists = event_target:dtp_ml_1 }
                                AND = { NOT = { has_country_flag = dtp_poi_off } NOT = { has_event_chain = dtp_marks_chain } }
                            }
                        }
                    }
                }
                dtp_q_sync = yes
            }''')
    save(e,evt)
    save(p,t)
    # B tab, both capital shortcuts and the empty-list variant.
    folder=m/'common/button_effects'
    p=folder/'dtp_quick_marks_01.txt';t=rd(p)
    s=block(t,'dtp_q_back')
    u=sub1(s,'fail_text = dtp_q_need_back OR = {','fail_text = dtp_q_need_back OR = { from = { has_country_flag = dtp_q_empty_back }')
    t=sub1(t,s,u)
    new=[]
    for j in ('0','1'):
        s=block(t,'dtp_q_tab3_'+j)
        new.append(s.replace('tab3_','tab7_').replace('value = 3','value = 7').replace('C = 13','C = 17'))
    allbtn='\n'.join(rd(q) for q in folder.glob('dtp_quick_marks*.txt'))
    new.append(block(allbtn,'dtp_q_empty3').replace('empty3','empty7').replace('value = 3','value = 7'))
    for alias,prefix,code in [('a','dtp_tc_',54),('b','dtp_rcp_',55)]:
        check='OR = { '+' '.join('AND = { from = { '+cv('dtp_pidx',i)+' } exists = event_target:'+prefix+str(i)+' event_target:'+prefix+str(i)+' = { exists = capital_scope capital_scope = { exists = solar_system } } }' for i in slots)+' }'
        new.append('''dtp_q_cap%s = {
    potential = { dtp_q_visible = yes }
    allow = { custom_tooltip = { fail_text = dtp_q_nocap%s %s } }
    effect = { hidden_effect = { dtp_q_send = { C = %d } } }
}'''%(alias,alias,check,code))
    save(p,t.rstrip()+'\n\n'+'\n\n'.join(new)+'\n')
    write_strings(m,'dtp_quick_marks',navtext)
def navgui(m):
    f=m/'interface/dtp_planet_editor.gui'
    text=rd(f);s=text.split('name = "dtp_marks_grip"')[1]
    cols=[(1,66),(2,47),(3,34),(7,34),(4,74),(5,45),(6,68)]
    x=-48;out=[]
    for k,w in cols:
        for j in range(2):
            a=next(l for l in s.splitlines() if 'name="dtp_q_tab%d_%d"'%(3 if k==7 else k,j) in l)
            if k==7:a=a.replace('dtp_q_tab3','dtp_q_tab7')
            out.append(pos(a,x,w))
        x+=w+4
    assert x==348
    a=s.index('effectbuttonType={name="dtp_q_tab1_0"')
    b=s.index('effectbuttonType={name="dtp_q_back"')
    assert s[a:b].count('effectbuttonType=')==12
    t=s[:a]+'\n'.join(out)+'\n'+s[b:]
    hint=next(l for l in s.splitlines() if 'name="dtp_q_hint"' in l)
    t=sub1(t,hint,'\n'.join([element('dtp_q_capa',-48,175,88,24,'btn_key','dtp_q_capa','dtp_q_capa_tt'),
        element('dtp_q_capb',44,175,88,24,'btn_key','dtp_q_capb','dtp_q_capb_tt'),pos(hint,136,68)]))
    for a in [l for l in s.splitlines() if 'name="dtp_q_empty3' in l]:
        t=sub1(t,a,a+'\n'+a.replace('dtp_q_empty3','dtp_q_empty7'))
    save(f,sub1(text,s,t))

navtext={
'dtp_q_tab7':('B','B','B'),
'dtp_q_tab7_tt':('Системы державы B. Назначьте B в «Выборе A и B». Повторное нажатие вернёт к началу списка.','List systems owned by empire B. Assign B in the empire selector. Press again to return to the first page.','列出帝国 B 的星系。请先在帝国选择面板中指定 B。再次点击可返回第一页。'),
'dtp_q_empty7':('§YДержава B не выбрана или у неё нет систем§!','§YSelect B or choose an empire with systems§!','§Y尚未选择帝国 B，或该帝国没有星系§!'),
'dtp_q_hint':('§gAlt+0–9§!','§gAlt+0–9§!','§gAlt+0–9§!'),
'dtp_q_back_tt':('Вернуть предыдущий центр, фильтр и страницу. Нажмите ещё раз, чтобы вернуться сюда. Список обновится.','Restore the last center, filter and page. Press again to switch back. The list refreshes.','恢复上一个中心、筛选条件和页码。再次点击即可切换回来。列表会刷新。'),
'dtp_q_need_back':('Сначала перейдите к соседям системы или к другой столице.','First visit a system’s neighbors or another capital.','请先查看某个星系的相邻星系，或选择其他首都。'),
'dtp_q_near_tt':('Сделать систему центром списка. Нажмите «Назад», чтобы вернуться на эту страницу. Метки и камера останутся на месте.','Set this system as the list center. Back restores this page. Marks and camera stay in place.','将此星系设为列表中心。点击“返回”可恢复本页。标记和镜头位置不变。'),
'dtp_q_home':('Домой','Home','母星'),
'dtp_q_home_tt':('Показать соседей вашей столицы. Для возврата нажмите «Назад».','Show systems around your capital. Use Back to return.','列出己方首都周围的星系。点击“返回”可还原。'),
'dtp_q_fastnext_tt':('Пропустить десять страниц. В списке меток пропущенные строки считаются с учётом уже снятых меток.','Skip ten pages. In the marked list, systems just unmarked on this page no longer count toward the jump.','前进十页。在标记列表中，本页已移除的标记不计入跳过的行数。'),
'dtp_q_counter_tt':('Всего общих меток. Нажмите на имя системы или Alt и номер строки. Знак §G+§! ставит метку, §Y−§! снимает.','Total shared marks. Click a name or press Alt and its row number. §G+§! marks a system, §Y−§! unmarks it.','共享标记总数。点击名称或按 Alt 加行号。§G+§! 添加标记，§Y−§! 移除标记。')}
for c in 'AB':
    key='dtp_q_cap'+c.lower()
    navtext[key]=(f'Столица {c}',f'Capital {c}',f'{c} 的首都')
    navtext[key+'_tt']=(f'Столица державы {c} станет строкой 0. Ниже появятся её соседи. Метки не изменятся. Кнопка «Назад» вернёт прежний список.',f'Show empire {c}’s capital in row 0 and its neighbors below. Keeps all marks. Back restores the previous list.',f'将帝国 {c} 的首都星系列在第 0 行，并在下方列出相邻星系。保留所有标记。点击“返回”可恢复之前的列表。')
    navtext['dtp_q_nocap'+c.lower()]=(f'Выберите державу {c} со столицей.',f'Choose an empire with a capital for {c}.',f'请为 {c} 选择一个拥有首都的帝国。')


# Item ownership and display are evaluated against the same global editor alias.
# Always compare the alias with this player's live A before using the existing dispatcher.
def catalogue(m):
    p=m/'interface/dtp_editor_windows.gui'
    whole=rd(p);s=whole.split('name = "dtp_ed_win_17"')[1].split('name = "dtp_ed_win_14"')[0]
    def fields(l):
        x,y,w,h=map(int,re.findall(r'[xy]=(-?\d+)',l)[:4])
        return dict(dict(re.findall(r'(\w+)="([^"]+)"',l)),x=x,y=y,w=w,h=h,line=l)
    items=[fields(l) for l in s.splitlines() if 'effectbuttonType={' in l]
    by={d['name']:d for d in items}
    folder=m/'common/button_effects'
    lookup={k:(p,body) for p in folder.glob('dtp_buttons_*.txt') for k,body in re.findall(r'(?ms)^(\w+) = (\{.*?^\})',rd(p))}
    updates=collections.defaultdict(dict)
    trig=[];fx=[];btn=[];ext=[];texts={};cells={};tips={};bulk=set();codes=set()
    def define(out,k,v):out.append('dtp_c_'+k+' = {\n    optimize_memory\n    '+v+'\n}')
    def button(k,pot,eff='',allow='always = yes'):
        btn.append('dtp_c_'+k+' = {\n    potential = { '+pot+' }\n    allow = { '+allow+' }\n    effect = { '+('hidden_effect = { '+eff+' }' if eff else '')+' }\n}')
    def choose(pattern):
        return '\n        '.join(('if' if i==1 else 'else_if')+' = { limit = { '+cv('dtp_pidx',i)+' } '+pattern.replace('@',str(i))+' }' for i in slots)
    def target(saved):
        return 'OR = {\n        '+'\n        '.join(('AND = { from = { '+cv('dtp_pidx',i)+' } exists = event_target:dtp_tc_@ '+
            ('exists = event_target:dtp_c_owner_@ ' if saved else '')+'event_target:dtp_tc_@ = { is_same_value = event_target:dtp_ev '+
            ('is_same_value = event_target:dtp_c_owner_@ ' if saved else '')+'} }').replace('@',str(i)) for i in slots)+'\n    }'
    define(trig,'view','from = { has_country_flag = dtp_ed_open '+cv('dtp_edtab',17)+' }')
    define(trig,'open','dtp_c_view = yes from = { NOT = { has_country_flag = dtp_c_wait } }')
    define(trig,'waiting','from = { has_country_flag = dtp_c_wait } dtp_c_view = yes')
    define(trig,'actor','dtp_c_view = yes from = { dwtiofn9 = yes has_country_flag = dtp_ok_tc } exists = event_target:dtp_ev')
    define(trig,'current','dtp_c_actor = yes\n    '+target(False))
    define(trig,'ready','dtp_c_waiting = yes dtp_c_actor = yes\n    from = { '+cv('dtp_edcat','dtp_c_cat')+' '+cv('dtp_edpg','dtp_c_page')+' }\n    '+target(True))
    define(fx,'drop','''remove_country_flag = dtp_c_wait
    set_variable = { which = dtp_c_id value = 0 }
    set_variable = { which = dtp_c_cell value = 0 }
    set_variable = { which = dtp_c_kind value = 0 }
    '''+choose('if = { limit = { exists = event_target:dtp_c_owner_@ } clear_global_event_target = dtp_c_owner_@ }'))
    define(fx,'stage','''dtp_disarm = yes
    from = {
        '''+choose('event_target:dtp_ev = { save_global_event_target_as = dtp_c_owner_@ }')+'''
        set_variable = { which = dtp_c_id value = $ID$ }
        set_variable = { which = dtp_c_kind value = $K$ }
        set_variable = { which = dtp_c_cell value = $CELL$ }
        set_variable = { which = dtp_c_cat value = dtp_edcat }
        set_variable = { which = dtp_c_page value = dtp_edpg }
        set_country_flag = dtp_c_wait
    }''')
    for what,typ in (('relic',1),('specimen',2)):
        cond='has_relic = $ITEM$' if typ==1 else 'has_specimen = $ITEM$'
        deny='' if typ==1 else ' limit = { event_target:dtp_ev = { can_give_specimen = $ITEM$ } }'
        define(fx,what,'''if = {
        limit = { dtp_c_open = yes dtp_c_current = yes $POT$ = yes $DLC$ = yes }
        if = {
            limit = { event_target:dtp_ev = { '''+cond+''' } }
            dtp_c_stage = { ID = $ID$ K = '''+str(typ)+''' CELL = $CELL$ }
        }
        '''+('else_if' if typ==2 else 'else')+' = {' +deny+'''
            from = {
                set_variable = { which = dtp_act value = $ID$ }
                dyth6y12 = yes
                country_event = { id = dtp.29999 }
            }
        }
    }''')
    define(trig,'archive','host_has_dlc = "Grand Archive"')
    define(trig,'base','always = yes')
    # Revalidate ownership on the confirmation click only. None of the 329 branches
    # runs while rendering the grid. A disappeared item can never be granted by Confirm.
    verify=collections.defaultdict(list)
    for i,d in enumerate(items):
        single=d['quadTextureSprite']=='GFX_dtp_ec'
        many=d['quadTextureSprite'] in ('GFX_dtp_btn_danger','GFX_dtp_btn_go') and d['w']==200 and d['x'] in (494,700)
        if not (single or many):continue
        name=d['effect'];path,body=lookup[name]
        code=int(re.search(r'which = dtp_act\s+value = (\d+)',body)[1])
        assert code not in codes and body.count('id = dtp.29999')==1
        codes.add(code)
        pot=re.search(r'potential = \{\s+(\w+) = yes\s+\}',body)[1]
        dlc='dtp_c_archive' if 'host_has_dlc' in body else 'dtp_c_base'
        guard='from = { '+cv('dtp_c_id',code)+' } '+pot+' = yes '+dlc+' = yes'
        if single:
            frame=items[i+2];icon=items[i+1]
            assert icon['effect']==name and frame['quadTextureSprite']=='GFX_dtp_sg'
            alias=re.search(r'has_(relic|specimen) = (\w+)',lookup[frame['effect']][1])
            what,key=alias.groups()
            typ=1 if what=='relic' else 2
            guard+=' event_target:dtp_ev = { has_'+what+' = '+key+' }'
            coord=(d['x'],d['y'],d['w'],d['h'])
            cell=cells.setdefault(coord,len(cells)+1)
            tips[d['tooltipText']]=(what,key)
            repl='dtp_c_%s = { POT = %s ID = %d ITEM = %s DLC = %s CELL = %d }'%(what,pot,code,key,dlc,cell)
        else:
            assert d['x'] in [494,700]
            typ=(3 if d['x']==494 else 4)+(2 if code>4166 else 0)
            bulk.add(d['tooltipText'])
            repl='if = { limit = { dtp_c_open = yes dtp_c_current = yes %s = yes %s = yes } dtp_c_stage = { ID = %d K = %d CELL = 0 } }'%(pot,dlc,code,typ)
        verify[typ].append('AND = { '+guard+' }')
        assert 'dtp_need_perm_state' in body and 'dtp_need_tc' in body
        b=body[:body.index('\n\teffect = {')]
        # One shared disabled reason; the grid, native images and item tooltips stay visible.
        b=sub1(b,'allow = {','allow = {\n        custom_tooltip = { fail_text = dtp_c_wait_tt from = { NOT = { has_country_flag = dtp_c_wait } } }')
        b+='\n\teffect = { hidden_effect = { '+repl+' } }\n}'
        updates[path][name]=b
    assert [len(verify[i]) for i in range(1,7)]==[68,261,2,2,3,3] and len(tips)==329
    for p0,changes in updates.items():
        t=rd(p0)
        t=re.sub(r'(?ms)^(\w+) = (\{.*?^\})',lambda z:z[1]+' = '+changes.get(z[1],z[2]),t)
        save(p0,t)
    for typ,parts in verify.items():
        define(trig,'verify_'+str(typ),'OR = {\n        '+'\n        '.join(parts)+'\n    }')
    # A pending action is consumed *before* entering the stock dispatcher.
    # Stale and duplicate requests terminate here. They cannot toggle the item.
    define(fx,'commit','''if = {
        limit = {
            dtp_c_ready = yes
            from = { check_variable = { which = dtp_c_kind value = $K$ } }
            OR = { AND = { from = { check_variable = { which = dtp_c_kind value = 1 } } dtp_c_verify_1 = yes } AND = { from = { check_variable = { which = dtp_c_kind value = 2 } } dtp_c_verify_2 = yes } AND = { from = { check_variable = { which = dtp_c_kind value = 3 } } dtp_c_verify_3 = yes } AND = { from = { check_variable = { which = dtp_c_kind value = 4 } } dtp_c_verify_4 = yes } AND = { from = { check_variable = { which = dtp_c_kind value = 5 } } dtp_c_verify_5 = yes } AND = { from = { check_variable = { which = dtp_c_kind value = 6 } } dtp_c_verify_6 = yes } }
        }
        from = {
            set_variable = { which = dtp_act value = dtp_c_id }
            dtp_c_drop = yes
            dyth6y12 = yes
            country_event = { id = dtp.29999 }
        }
    }
    else_if = { limit = { dtp_c_waiting = yes } from = { dtp_c_drop = yes } }''')
    p0=m/'common/scripted_effects/dtp_scripted_effects.txt'
    t=rd(p0);part=block(t,'dtp_disarm')
    save(p0,sub1(t,part,sub1(part,'remove_country_flag = dtp_u_fed','remove_country_flag = dtp_u_fed\n        if = { limit = { has_country_flag = dtp_c_wait } dtp_c_drop = yes }')))
    # Category, page, "Me", panel and force toggles deliberately bypass dtp_disarm.
    # Invalidate the collection request only, preserving unrelated confirmations.
    p0=next(p for p in (m/'common/scripted_effects').glob('dtp_scripted_effects*.txt') if '\ndyszsbn5 = {' in rd(p))
    t=rd(p0);part=block(t,'dyszsbn5')
    save(p0,sub1(t,part,sub1(part,'optimize_memory','optimize_memory\n    if = { limit = { has_country_flag = dtp_c_wait } dtp_c_drop = yes }')))
    # Event-tab navigation bypasses the common dispatcher. Drop any pending decision on exit.
    p0=m/'events/dtp_events.txt';t=rd(p0)
    part=re.search(r'(?ms)^country_event = \{\n\s*id = dtp\.1977\n.*?^\}',t)[0]
    assert part.count('set_country_flag = dtp_ed_open')==17
    save(p0,sub1(t,part,part.replace('set_country_flag = dtp_ed_open','if = { limit = { has_country_flag = dtp_c_wait } dtp_c_drop = yes }\n            set_country_flag = dtp_ed_open')))
    # Keep the header icon. The old title and subtitle give way to a confirmation strip.
    button('caption','dtp_c_open = yes')
    u=s
    for k in ('dqqs385u','dqs3w2af'):
        old=by[k]['line']
        u=sub1(u,old,old.replace('effect="dqllmymk"','effect="dtp_c_caption"'))
    head=next(q for q in items if q['quadTextureSprite']=='GFX_dtp_ebanner_17')
    y=head['y']+3;h=head['h']-6
    for typ in range(1,7):
        show='dtp_c_waiting = yes from = { '+cv('dtp_c_kind',typ)+' }'
        k=str(typ)
        button('note'+k,show)
        button('confirm'+k,show,'dtp_c_commit = { K = '+k+' }','custom_tooltip = { fail_text = dtp_c_changed dtp_c_ready = yes }')
        ext.append(element('dtp_c_note'+k,264,y,435,h,'label','dtp_c_note'+k,passive=True))
        ext.append(element('dtp_c_confirm'+k,705,y,240,h,'btn_go' if typ in [3,5] else 'btn_danger','dtp_c_confirm'+k,'dtp_c_confirm'+k+'_tt'))
    button('cancel','dtp_c_waiting = yes','if = { limit = { dtp_c_waiting = yes } from = { dtp_c_drop = yes } }')
    ext.append(element('dtp_c_cancel',950,y,146,h,'btn','dtp_c_cancel','dtp_c_cancel_tt'))
    for (x,y,w,h),i in cells.items():
        button('pick'+str(i),'from = { has_country_flag = dtp_c_wait '+cv('dtp_c_cell',i)+' } dtp_c_view = yes')
        ext.append(element('dtp_c_pick'+str(i),x,y,w,h,'sy',passive=True))
    anchor=[l for l in u.splitlines() if 'effectbuttonType={' in l][-1]
    u=sub1(u,anchor,anchor+'\n\t\t\t'+'\n\t\t\t'.join(ext))
    save(p,sub1(whole,s,u))
    for foldername,data in [('button_effects',btn),('scripted_effects',fx),('scripted_triggers',trig)]:
        save(m/'common'/foldername/'dtp_collection.txt','\n\n'.join(data)+'\n')
    translation(m,tips,bulk)
    print('Collection:',len(codes),'operations,',len(cells),'reused cell positions,',len(ext),'new GUI elements.')


ctext={
 'wait_tt':('Сначала подтвердите или отмените выбор вверху каталога.','Confirm or cancel the pending action at the top of the collection.','请先在收藏面板上方确认或取消当前操作。'),
 'changed':('Проверьте державу A и права. Отмените выбор и снова откройте нужную карточку.','Check empire A and permissions. Cancel, then select the item again.','请检查帝国 A 和权限，取消后重新选择。'),
 'cancel':('Отмена','Cancel','取消'),
 'cancel_tt':('Снять выделение. Коллекция останется без изменений.','Clear the selection and keep the collection unchanged.','取消选择。收藏保持不变。'),
 'tip_relic':('§GНажмите, чтобы выдать реликвию державе A.§!\\nЗелёная рамка означает, что реликвия уже у A. Для изъятия нажмите на неё и подтвердите действие вверху.','§GClick to give this relic to empire A.§!\\nA green border means A already owns it. To remove it, select it and confirm at the top.','§G点击将遗珍给予帝国 A。§!\\n绿框表示 A 已拥有该遗珍。如需收回，请选中它并在上方确认。'),
 'tip_specimen':('§GНажмите, чтобы выдать экспонат державе A.§! Нужно место на витрине.\\nЗелёная рамка означает, что экспонат уже у A. Для §Rуничтожения§! выберите его и подтвердите действие вверху.','§GClick to give this specimen to empire A.§! Requires exhibit space.\\nA green border means A already owns it. To §Rdestroy§! it, select it and confirm at the top.','§G点击将样本给予帝国 A。§!需要展柜空位。\\n绿框表示 A 已拥有该样本。如需§R销毁§!，请选中它并在上方确认。'),
 'tip_all':('Действие охватывает все страницы раздела. Подтвердите его вверху каталога.','Covers every page in this section. Confirm at the top of the collection.','此操作适用于本分类的所有页面。请在收藏面板上方确认。')}
choices=[
 (('§YВыбрана реликвия в золотой рамке§!','§YRelic selected in gold§!','§Y已选中金框遗珍§!'),('Забрать реликвию','Remove from A','从 A 收回'),('Забрать у державы A только выделенную реликвию.','Remove just the selected relic from empire A.','仅从帝国 A 收回选中的遗珍。')),
 (('§YВыбран экспонат в золотой рамке§!','§YSpecimen selected in gold§!','§Y已选中金框样本§!'),('Уничтожить экспонат','Destroy specimen','销毁 A 的样本'),('Уничтожить выделенный экспонат державы A. Отменить это действие нельзя.','Destroy the selected specimen owned by empire A. This cannot be undone.','销毁帝国 A 的选中样本。此操作无法撤销。')),
 (('§YВсе реликвии раздела • все страницы§!','§YAll relics in this section • all pages§!','§Y当前分类所有页面的全部遗珍§!'),('Выдать недостающие','Give missing relics','补齐遗珍'),('Выдать державе A все недостающие реликвии открытого раздела.','Give A all missing relics from the current section.','向 A 发放当前分类中尚未拥有的全部遗珍。')),
 (('§RЗабрать все реликвии раздела у A?§!','§RRemove all relics in this section from A?§!','§R从 A 收回当前分类的所有遗珍？§!'),('Забрать весь раздел','Remove all relics','全部收回'),('Забрать у A реликвии со всех страниц этого раздела.','Remove A’s relics from every page of the current section.','从 A 收回此分类所有页面的遗珍。')),
 (('§YЗаполнить свободные витрины A?§!','§YFill A’s available exhibit slots?§!','§Y填满 A 的空闲展柜？§!'),('Заполнить витрины','Fill exhibits','填满展柜'),('Выдать недостающие экспонаты текущего типа по порядку, пока есть место.','Give A missing specimens of this type in list order while there is room.','按顺序补充该类别中尚未拥有的样本，直到展柜已满。')),
 (('§RУничтожить все экспонаты раздела у A?§!','§RDestroy all of A’s specimens in this section?§!','§R销毁 A 在此分类中的所有样本？§!'),('Уничтожить весь раздел','Destroy all specimens','销毁全部样本'),('Уничтожить экспонаты этого раздела на всех страницах. Отменить это действие нельзя.','Destroy all specimens of this type across all pages. This cannot be undone.','销毁该分类所有页面的样本。此操作无法撤销。'))]
for j,(note,yes,tt) in enumerate(choices,1):
    ctext['note'+str(j)]=note;ctext['confirm'+str(j)]=yes;ctext['confirm'+str(j)+'_tt']=tt
def translation(m,tips,bulk):
    write_strings(m,'dtp_collection',{'dtp_c_'+k:v for k,v in ctext.items()})
    for folder in (m/'localisation').iterdir():
        j=langidx(folder)
        seen=set()
        def patch(q):
            key,txt=q.groups()
            if key in tips:
                what,source=tips[key]
                assert '$'+source+'$' in txt,(key,source,txt[:90])
                assert '\\n\\n' in txt
                txt=txt.rsplit('\\n\\n',1)[0]+'\\n\\n$dtp_c_tip_'+what+'$'
            elif key in bulk:txt+='\\n$dtp_c_tip_all$'
            elif key=='dtp_o_relics_tt':txt=('Открыть коллекцию державы A. Зелёная рамка отмечает уже полученные предметы. Изъятие и действия со всем разделом требуют подтверждения.','Open empire A’s collection. Green borders indicate owned items. Removals and whole-section actions require confirmation.','打开帝国 A 的收藏。绿框表示已拥有。移除物品或操作整个分类时需要确认。')[j]
            elif key=='dqs3w2af':txt=('§GЗелёная рамка§!  •  уже у A','§GGreen border§!  •  owned by A','§G绿框§!  •  A 已拥有')[j]
            elif key=='dqoi186k':txt=txt.replace('12.4.1','12.4.2')
            elif key in ('dqrv3mrv','dq2cirum','dqqoocj8') and txt.count('§')%2:txt+='§!'
            else:return q[0]
            seen.add(key)
            return ' '+key+':0 "'+txt+'"'
        for f in folder.glob('*.yml'):
            t=rd(f);s=re.sub(r'(?m)^ (\w+):0 "(.*)"$',patch,t)
            if s!=t:save(f,s)
        assert set(tips)|set(bulk)|{'dtp_o_relics_tt','dqs3w2af','dqoi186k'}<=seen
# Only DTP decorative backgrounds that became unreachable after the 12.4.1 native icon pass.
# Never touch game references or the supplied resource DDS.
def prune(mods):
    m=mods[0]
    p=m/'interface/dtp_toolpack.gfx'
    t=rd(p)
    used=set()
    for mod in mods:
        for folder in ['interface','common','events','localisation']:
            for f in (mod/folder).rglob('*'):
                if f.is_file() and f!=p and f.suffix in ('.gui','.gfx','.txt','.yml'):
                    used.update(re.findall(r'GFX_dtp_(\w+)',rd(f)))
    paths=set()
    def entry(q):
        name=q[1]
        if name in used or not(name.startswith('ib_') or name in ('ico5','ico6')):return q[0]
        path=re.search(r'(?i)textureFile = "(gfx/interface/dtp/[^/]+\.dds)"',q[0])[1]
        assert path not in paths
        paths.add(path)
        return ''
    t=re.sub(r'(?ms)^[ \t]*(?:spriteType|corneredTileSpriteType) = \{\s*name = "GFX_dtp_(\w+)".*?^[ \t]*\}\n',entry,t)
    assert len(paths)==47,paths
    assert all(f not in t and (m/f).is_file() for f in paths)
    size=sum((m/f).stat().st_size for f in paths)
    assert size==1114816,size
    save(p,t)
    for f in paths:(m/f).unlink()
    print('Removed only unused DTP artwork:',len(paths),'files,',size,'bytes')
def apply(mods):
    m=mods[0]
    navigation(m)
    for mod in mods:navgui(mod)
    catalogue(m)
    prune(mods)
    for mod in mods:
        for f in (mod/'descriptor.mod',mod.parent/(mod.name+'.mod'),mod/'README.txt'):
            if f.is_file():save(f,rd(f).replace('12.4.1','12.4.2'))
if __name__=='__main__':apply([Path(p)for p in sys.argv[1:]])

