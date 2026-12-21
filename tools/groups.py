#!/usr/bin/env python3
"""DTP 12.5.0. Apply to a clean 12.4.3 copy. Both layouts use the same commands.
python3 -B dtp_toolpack/tools/groups.py dtp_toolpack [dtp_toolpack_uiod]
"""
from recipients import rd,save,sub1,block,cv,sv,element,langidx,write_strings,fr,AND,nt,ex,at,clear,cmd,send,comp,condlist,OPS
from pathlib import Path
import re,sys
def key(n):return 'dtp_v_'+str(n)
def ev(n):return key(n)+' = yes'
def flag(n):return 'has_country_flag = '+key(n)
def setf(n):return 'set_country_flag = '+key(n)
def drop(n):return 'remove_country_flag = '+key(n)
def cfg(n,cond):return key(n)+' = {\n    optimize_memory\n    '+cond.strip()+'\n}'
def choose(conditions,otherwise=''):
    return '\n    '.join(('if' if j==0 else 'else_if')+' = { limit = { '+a+' } '+b+' }' for j,(a,b) in enumerate(conditions))+('\n    else = { '+otherwise+' }' if otherwise else '')
def slotcall(k):
    return choose([(fr(cv('dtp_pidx',n)),key(k)+' = { I = '+str(n)+' }') for n in range(1,17)])
def saved(n):return 'bank'+str(n)+'_$I$'
def save_defs(m,d,x):
    save(m/'common'/d/'dtp_groups.txt','# Debug Toolpack 12.5.0\n'+'\n\n'.join(x)+'\n')
def bounds(s,start):
    depth=0
    for i in range(s.index('{',start),len(s)):
        if s[i]=='{':depth+=1
        if s[i]=='}':
            depth-=1
            if not depth:return i+1
    raise ValueError(start)
def skip(s,p):return s[s.index(p):bounds(s,s.index(p))]
def page(m,T,F):
    # The current editor is a shared view, never a shared selection. One
    # per-seat bit on each chosen empire survives handing the view to another host.
    T.extend([cfg('seat',fr(cv('dtp_pidx',1,'>=')+' '+cv('dtp_pidx',16,'<=')+' '+nt(flag('blocked')))),
              cfg('editor','dtp_b_view = yes dtp_b_owner = yes '+fr(flag('edit'))),
              cfg('checked',condlist([AND(fr(cv('dtp_pidx',i))+' '+flag('pick_'+str(i)))for i in range(1,17)])),
              cfg('eligible','dx0wny0 = yes '+condlist([AND(fr(nt(flag('custom')))+' is_ai = no'),AND(fr(flag('custom'))+' '+ev('checked'))])),
              cfg('ai_changed',condlist([AND('is_ai = yes '+nt(flag('ai'))),AND('is_ai = no '+flag('ai'))]))])
    f=m/'common/scripted_triggers/dtp_recipients.txt'
    s=rd(f);s=sub1(s,'dtp_b_view = yes dtp_b_owner = yes','dtp_b_view = yes dtp_b_owner = yes '+fr(nt(flag('edit'))))
    s=sub1(s,'is_ai = no dx0wny0 = yes',ev('eligible'));save(f,s)
    f=m/'common/scripted_effects/dtp_recipients.txt';s=rd(f)
    leave=block(s,'dtp_b_leave')
    old=leave
    leave=leave.replace('limit = { has_country_flag = dtp_b_member }','limit = { OR = { has_country_flag = dtp_b_member '+flag('ai')+' } }').replace('remove_country_flag = dtp_b_member','remove_country_flag = dtp_b_member '+drop('ai'))
    # Clear the closing admin's scratch marks, even when another admin has
    # taken over the shared list. Two saved groups are intentionally retained.
    clean=choose([(cv('dtp_pidx',i),'every_country = { limit = { '+flag('pick_'+str(i))+' } '+drop('pick_'+str(i))+' }')for i in range(1,17)])
    leave=sub1(leave,'remove_country_flag = dtp_b_wait',comp(flag('custom'),clean)+'\n        '+drop('edit')+' '+drop('custom')+' '+drop('saved')+' '+drop('loaded')+' remove_country_flag = dtp_b_wait')
    s=sub1(s,old,leave)
    old=block(s,'dtp_b_list')
    remember=choose([('is_ai = yes',setf('ai'))],comp(flag('ai'),drop('ai')))
    new=old.replace('set_country_flag = dtp_b_member','set_country_flag = dtp_b_member\n            '+remember).replace('remove_country_flag = dtp_b_member','remove_country_flag = dtp_b_member '+drop('ai'))
    s=sub1(s,old,new)
    ver=block(s,'dtp_b_verify')
    s=sub1(s,ver,ver.replace('NOT = { has_country_flag = dtp_b_member }','OR = { NOT = { has_country_flag = dtp_b_member } '+ev('ai_changed')+' }'))
    save(f,s)
    # Use the same pagination math as preview. The editor counts visible
    # candidates and checked entries in one pass. Direct row clicks do no scan.
    a=old.index('    from = {')
    b=old.index('            from = { change_variable')
    start=old[a:b].replace('dtp_b_eligible = yes','dx0wny0 = yes').replace('set_country_flag = dtp_b_member','').replace('set_variable = { which = dtp_b_at value = 0 }',sv(key('count'),0)+' '+sv('dtp_b_at',0))
    rest=old[b:].rsplit('}',1)[0].replace('remove_country_flag = dtp_b_member','remove_country_flag = dtp_b_member '+drop('ai'))
    rest=rest.replace('dtp_b_total','dtp_v_pool')
    pick='pick_$I$'
    preset=[(fr(cmd(111)),choose([('is_ai = no',setf(pick))],drop(pick))),
            (fr(cmd(112)),choose([('is_ai = yes',setf(pick))],drop(pick))),
            (fr(cmd(113)),choose([('OR = { is_same_value = event_target:dtp_t is_in_federation_with = event_target:dtp_t }',setf(pick))],drop(pick))),
            (fr(cmd(114)),choose([('is_subject = yes overlord = { is_same_value = event_target:dtp_t }',setf(pick))],drop(pick))),
            (fr(cmd(115)),choose([(flag(pick),drop(pick))],setf(pick))),
            (fr(cmd(116)),drop(pick))]
    for j in [1,2]:
        preset.extend([(fr(cmd(115+2*j)),choose([(flag(pick),setf(saved(j)))],drop(saved(j)))),
                       (fr(cmd(116+2*j)),choose([(flag(saved(j)),setf(pick))],drop(pick)))])
    # Opening from the initial preview copies exactly its current members.
    preset.insert(0,(fr(cmd(110)+' '+nt(flag('custom'))),choose([('has_country_flag = dtp_b_member',setf(pick))],drop(pick))))
    start=start.replace('        if = {\n            limit = { dx0wny0 = yes }','        '+comp(flag('ai'),drop('ai'))+'\n        if = {\n            limit = { dx0wny0 = yes }')
    assert 'dx0wny0' in start
    pre=block(s,'dtp_b_snapshot').split('    dtp_b_list = yes')[0].split('optimize_memory\n',1)[1]
    pre=pre.replace(sv('dtp_b_skip',0),'')
    rows=old.split('optimize_memory\n',1)[1][:a-old.index('optimize_memory\n')-len('optimize_memory\n')]
    body=pre+rows+start+'            '+choose(preset)+'\n            '+choose([(flag(pick),'set_country_flag = dtp_b_member '+fr('change_variable = { which = dtp_v_count value = 1 }'))],comp('has_country_flag = dtp_b_member','remove_country_flag = dtp_b_member'))+'\n'+rest
    body+='\n    '+fr(setf('custom')+' '+setf('edit')+' '+drop('saved')+' '+drop('loaded')+' remove_country_flag = dtp_b_changed')
    for j in [1,2]:
        body+='\n    '+comp(fr(cmd(115+2*j)),fr(setf('saved')+' '+setf('has'+str(j))+' '+sv(key('bank'),j)))
        body+='\n    '+comp(fr(cmd(116+2*j)),fr(setf('loaded')+' '+sv(key('bank'),j)))
    F.append(cfg('page',body))
    # Buttons send an explicit desired state. Replaying a command cannot
    # invert the same selection twice. No global collection is rebuilt here.
    todo=[]
    for j in range(1,11):
        row='dtp_b_row_'+str(j)
        for add,n in [(True,130+j),(False,140+j)]:
            guard=fr(cmd(n))+' '+ex(row)+' '+at(row,'dx0wny0 = yes '+(nt(flag(pick)) if add else flag(pick)))
            apply=(setf(pick)+' set_country_flag = dtp_b_member') if add else (drop(pick)+' remove_country_flag = dtp_b_member')
            apply+=' '+fr(drop('saved')+' '+drop('loaded')+' '+('change_variable' if add else 'subtract_variable')+' = { which = dtp_v_count value = 1 }')
            todo.append((guard,at(row,apply)))
    F.append(cfg('toggle',choose(todo)))
    # Go back to the first page if vanished empires left an empty page.
    F.append(cfg('fill',slotcall('page')))
    F.append(cfg('switch',slotcall('toggle')))
    F.append(cfg('draw','dtp_v_fill = yes\n    '+comp(fr(cv('dtp_b_at',0,'<=')+' '+cv('dtp_b_skip',0,'>')),fr(sv('dtp_b_skip',0))+' dtp_v_fill = yes')))
def grants(m,F):
    # Move the exact six grant bodies into a single, verified recipient
    # loop in dtpu.2. The old numeric dispatchers must no longer grant to
    # every human, even if a stale click arrives from the previous version.
    f=m/'events/dtp_dispatch_01.txt';src=rd(f)
    p=m/'events/dtp_workshop.txt';s=rd(p)
    for i,(ident,action) in enumerate(OPS,1):
        needle='limit = { '+fr(cv('dtp_act',action))+' }'
        assert src.count(needle)==2
        head=src.index(needle)
        last=src.index(needle,head+1)
        h=src.index('every_country = {',last)
        assert not src[last+len(needle):h].strip()
        orig=src[h:bounds(src,h)]
        inner=orig.split('limit = { is_ai = no dx0wny0 = yes }',1)[1].rsplit('}',1)[0].strip()
        assert inner and 'every_country' not in inner
        F.append(cfg('reward_'+str(i),inner))
        src=src[:h]+'from = { set_variable = { which = dtp_rr value = 0 } }'+src[h+len(orig):]
        off=src.index('from = {',head+len(needle))
        src=src[:off]+fr(sv('dtp_rk',0)+' '+sv('dtp_rr',0)+' '+sv('dtp_rc',119+i))+src[bounds(src,off):]
        code=119+i
        # The snapshot is validated immediately before this loop. Each
        # marked country can be visited once, regardless of roles A and B.
        grant='''else = {
                    every_country = {
                        limit = { has_country_flag = dtp_b_member dtp_b_eligible = yes }
                        dtp_v_reward_%d = yes
                    }
                    from = {
                        set_variable = { which = dtp_rc value = %d }
                        set_variable = { which = dtp_rr value = 1 }
                        set_variable = { which = dtp_last_code value = dtp_rc }
                        set_variable = { which = dtp_last_ok value = 1 }
                        set_variable = { which = dtp_v_last value = dtp_b_total }
                    }
                    dtp_u_push = yes
                    from = { dtp_b_leave = yes }
                }'''%(i,code)
        s=sub1(s,'else = { from = { dtp_b_leave = yes } '+fr(sv('dtp_act',action)+' '+sv('dtp_dis',1)+' country_event = { id = dtp.29999 }')+' }',grant)
    save(f,src)
    s=s.replace('set_country_flag = dtp_b_wait',drop('custom')+' '+drop('edit')+' set_country_flag = dtp_b_wait')
    # Preserve the shared reader until cancel, including recovery from a
    # second host taking over. Commands must additionally pass event-side checks.
    old=fr('remove_country_flag = dtp_b_changed')+' dtp_b_snapshot = yes'
    s=sub1(s,old,choose([(fr(flag('edit'))+' '+ev('seat'),fr(sv('dtp_b_skip',0))+' '+ev('draw'))],old))
    s=s.replace(cmd(103),cmd(103)+' '+AND(cv('dtp_u_cmd',110,'>=')+' '+cv('dtp_u_cmd',150,'<=')),1)
    base=ev('seat')+' dtp_b_allowed = yes '
    live=base+ev('editor')
    valid=base+'dtp_b_live = yes'
    rules=[(cmd(110)+' '+valid,fr(sv('dtp_b_skip',0))+' '+ev('draw'))]
    for n in range(111,124):
        cond=live
        if n==113:cond+=' '+ex('dtp_t')+' '+at('dtp_t','has_federation = yes')
        if n==114:cond+=' '+ex('dtp_t')
        if n in [118,120]:cond+=' '+fr(flag('has'+str((n-116)//2)))
        q=sv('dtp_b_skip',0)
        if n==121:cond+=' '+fr(cv('dtp_b_skip',0,'>'));q='subtract_variable = { which = dtp_b_skip value = 10 }'
        if n==122:cond+=' '+fr(cv('dtp_b_at',10,'>'));q='change_variable = { which = dtp_b_skip value = 10 }'
        rules.append((cmd(n)+' '+cond,fr(q)+' '+ev('draw')))
    rules.append((cmd(124)+' '+live+' '+fr(cv('dtp_v_count',0,'>')),fr(drop('edit')+' '+drop('saved')+' '+drop('loaded'))+' dtp_b_snapshot = yes '+comp(fr(nt(cv('dtp_b_total','dtp_v_count'))),fr('set_country_flag = dtp_b_changed'))))
    rules.append((cv('dtp_u_cmd',131,'>=')+' '+cv('dtp_u_cmd',150,'<=')+' '+live,ev('switch')))
    new='''\n        else_if = {
            limit = { check_variable = { which = dtp_u_cmd value >= 110 } check_variable = { which = dtp_u_cmd value <= 150 } }
            '''+choose(rules).replace('\n    ','\n            ')+'''
        }'''
    anchor='\n\t\telse_if = {\n\t\t\tlimit = { '+cmd(28)+' }'
    save(p,sub1(s,anchor,new+anchor))

def button(n,p,a='always = yes',act=0):
    return key(n)+' = {\n    potential = { '+p+' }\n    allow = { '+a+' }\n    effect = { '+('hidden_effect = { '+send(act)+' }' if act else '')+' }\n}'
def layout(m):
    f=m/'interface/dtp_planet_editor.gui';s=rd(f);u,end=s.split('name = "dtp_marks_grip"')
    small='name="dtp_b_head" position={x=-668 y=106}' not in u
    def y(z):return 56+round((z-56)*.86) if small else z
    out=[];buttons=[]
    def widget(n,x,z,w,h,style,bt='',tt='',fx='',live=False,left=False):
        a=element(key(n),x,y(z),w,y(z+h)-y(z),style,key(bt)if bt else '',key(tt)if tt else '',key(fx or n),not live)
        if left:a=a[:-1]+' format=left}'
        out.append(a)
    edit=ev('editor');live='dtp_b_live = yes'
    def label(n,x,z,w,h,v=edit,style='label',text='',left=False):
        buttons.append(button(n,v));widget(n,x,z,w,h,style,text or n,left=left)
    def action(n,x,z,w,h,style,code,allow='',v=edit):
        rule='dtp_b_allowed = yes '+ev('seat')+' '+allow
        buttons.append(button(n,v,'custom_tooltip = { fail_text = '+key('locked')+' '+rule+' }',code))
        widget(n,x,z,w,h,style,n,n+'_tt',live=True)
    u=sub1(u,'name="dtp_b_refresh" position={x=-493 y='+str(y(570))+'} size={x=516','name="dtp_b_refresh" position={x=-493 y='+str(y(570))+'} size={x=250')
    u=re.sub(r'(name="dtp_b_title".*?effect=")dtp_b_head"',r'\1dtp_v_oldtitle"',u)
    buttons.append(button('oldtitle','dtp_b_view = yes '+fr(nt(flag('edit')))))
    action('open',-236,570,259,32,'btn_win',110,v=live)
    label('title',-653,111,462,30,left=True)
    label('count',-188,111,376,30)
    for j,(n,w) in enumerate(zip(['people','ai','fed','subs','invert','clear'],[118,91,175,148,174,130])):
        if not j:x=-668
        guard=''
        if j in [2,3]:
            guard=ex('dtp_b_a')
            if j==2:guard+=' '+at('dtp_b_a','has_federation = yes')
        action(n,x,151,w,30,'btn_key' if j<4 else ('btn' if j==4 else 'btn_warn'),111+j,guard)
        x+=w+6
    assert x==204
    for j in [1,2]:
        x=-668+436*(j-1)
        action('save'+str(j),x,186,211,29,'btn',115+2*j,fr(cv('dtp_v_count',0,'>')))
        action('load'+str(j),x+217,186,213,29,'btn_win',116+2*j,fr(flag('has'+str(j))))
    for j in range(1,11):
        z=221+(j-1)*34;no=str(j);who='dtp_b_row_'+no
        base=edit+' '+ex(who)
        buttons.append(button('back'+no,base))
        widget('back'+no,-668,z,866,30,'card')
        for add,n in [(True,'plus'),(False,'minus')]:
            k=n+no;state='has_country_flag = dtp_b_member'
            cond=base+' '+at(who,nt(state) if add else state)
            buttons.append(button(k,cond,'dtp_b_allowed = yes '+ev('seat'),(130 if add else 140)+j))
            widget(k,-668,z,434,30,'btn' if add else 'btn_go','name'+no,'hint'+no,live=True,left=True)
            widget('check'+k,58,z,140,30,'btn_key' if add else 'btn_go',n,'hint'+no,k,True)
        for tag,x,w,test,style in [('human',-230,95,'is_ai = no','label'),('cpu',-230,95,'is_ai = yes','label'),
                                    ('you',-132,81,'is_same_value = from','label'),('a',-48,48,'is_same_value = event_target:dtp_b_a','btn_on'),
                                    ('b',4,48,'is_same_value = event_target:dtp_b_b','label')]:
            show=base+' '+(ex('dtp_b_'+tag)+' ' if tag in ('a','b')else '')+at(who,test)
            label(tag+no,x,z+2,w,26,show,style,tag)
    action('prev',-668,570,168,32,'btn_key',121,fr(cv('dtp_b_skip',0,'>')))
    action('next',30,570,168,32,'btn_key',122,fr(cv('dtp_b_at',10,'>')))
    action('reload',-493,570,516,32,'btn',123)
    # Review and final confirmation are vertically separated. A double
    # click on Review cannot also activate Give.
    action('review',-668,609,866,37,'btn_go',124,fr(cv('dtp_v_count',0,'>')))
    label('tip',-410,657,608,44,edit+' '+fr(nt(flag('saved'))+' '+nt(flag('loaded'))))
    for n in ('saved','loaded'):
        label(n,-410,657,608,44,edit+' '+fr(flag(n)),'card')
    # A and B on review get an AI label when applicable. Rows use the
    # snapshot, never the transient classification from another admin.
    for j in range(1,11):
        no=str(j);base=live+' '+ex('dtp_b_row_'+no)
        label('bot'+no,-226,223+(j-1)*34,94,26,base+' '+at('dtp_b_row_'+no,flag('ai')),text='cpu')
        u=re.sub(r'(name="dtp_b_row'+no+r'" .+?size=\{x=)532',r'\g<1>432',u)
    log=next(l for l in u.splitlines() if 'name="dtp_u_ok117"' in l)
    rows=[l for l in u.splitlines()if 'name="dtp_u_row117_' in l]
    assert len(rows)==8
    for q in range(120,126):
        for line in [log]+rows:out.append(line.replace('117',str(q)))
    for q in (120,121,122,123,124,125):
        for j in range(1,9):
            old='buttonText="dtp_u_log'+str(q)+'" effect="dtp_u_row'+str(q)+'_'+str(j)+'"'
            new=old.replace('log'+str(q)+'"','log'+str(q)+'_'+str(j)+'"')
            out=[l.replace(old,new)for l in out]
    anchor=next(l for l in u.splitlines()if 'name="dtp_b_cancel"' in l)
    assert all(l.count('{')==l.count('}')for l in out)
    save(f,sub1(u,anchor,anchor+'\n'+'\n'.join(out))+'name = "dtp_marks_grip"'+end)
    return buttons
def journal(m,buttons):
    f=m/'common/button_effects/dtp_workshop.txt';s=rd(f)
    for q in range(120,126):
        for n in ['dtp_u_ok117']+['dtp_u_row117_'+str(j) for j in range(1,9)]:
            buttons.append(block(s,n).replace('117',str(q)))
    f=m/'common/scripted_effects/dtp_workshop.txt';s=rd(f)
    for j in range(7,0,-1):
        a=sv('dtp_logres_'+str(j+1),'dtp_logres_'+str(j))
        s=sub1(s,a,a+'\n            '+comp('is_variable_set = '+key('log'+str(j)),sv(key('log'+str(j+1)),key('log'+str(j)))))
    a=sv('dtp_logres_1','dtp_last_ok')
    s=sub1(s,a,a+'\n        '+comp(cv('dtp_last_code',120,'>=')+' '+cv('dtp_last_code',125,'<='),sv(key('log1'),'dtp_b_total')))
    a=cv('dtp_last_code',118)
    s=sub1(s,a,a+'\n                        '+'\n                        '.join(cv('dtp_last_code',j)for j in [7,32,77,*range(120,126)]))
    k='\tif = {\n\t\tlimit = {\n\t\t\texists = event_target:dtp_t\n\t\t\tfrom = {\n\t\t\t\tNOT = {\n\t\t\t\t\tOR = {'
    dest=comp(fr(cv('dtp_last_code',7)+' '+cv('dtp_last_ok',1))+' '+ex('dtp_r'),at('dtp_r','save_global_event_target_as = dtp_log1_tgt'))
    s=sub1(s,k,'\t'+dest+'\n\telse_'+k[1:])
    save(f,s)

def locale(m):
    l={};edit={}
    def add(n,*words):
        assert len(words)==3
        l[key(n)]=words
    def tip(n,*args):add(n+'_tt',*args)
    add('title','§YВЫБОР ПОЛУЧАТЕЛЕЙ§!','§YSELECT RECIPIENTS§!','§Y选择接收方§!')
    add('count','Выбрано   §Y[From.dtp_v_count]§! из [From.dtp_v_pool]','Selected   §Y[From.dtp_v_count]§! of [From.dtp_v_pool]','已选   §Y[From.dtp_v_count]§! / [From.dtp_v_pool]')
    add('open','Изменить список','Edit recipients','编辑名单')
    tip('open','Выбрать отдельные державы, в том числе ИИ. Сначала проверьте список, затем подтвердите выдачу.','Choose individual empires, including AI. Review the list before confirming.','可单独选择帝国，包括 AI。核对名单后再确认发放。')
    add('people','Игроки','Players','玩家')
    add('ai','ИИ','AI','AI')
    add('fed','Федерация A','A’s federation','A 所在联邦')
    add('subs','Вассалы A','A’s subjects','A 的附属国')
    add('invert','Инвертировать','Invert','反选')
    add('clear','Очистить','Clear','清空')
    tip('people','Заменить выбор державами игроков, включая вашу. На всех страницах.','Replace the selection with all player empires, including yours, on every page.','改为选择所有页面上的玩家帝国，包括你的帝国。')
    tip('ai','Выбрать только державы под управлением ИИ на всех страницах.','Select only AI empires on every page.','仅选择所有页面上的 AI 帝国。')
    tip('fed','Заменить выбор членами федерации державы A, включая A. Держава A должна состоять в федерации.','Replace the selection with members of A’s federation, including A. Requires A to be a member.','仅选择 A 所在联邦的全部成员，包括 A。A 必须已加入联邦。')
    tip('subs','Выбрать прямых подданных державы A всех типов. Сама A не включается.','Select all direct subjects of A, of any type. Excludes A itself.','选择 A 的所有直属附属国，涵盖全部类型，不包括 A 本身。')
    tip('invert','Выбрать всех пропущенных и снять выбор с остальных на всех страницах.','Select unchecked empires and clear checked empires on every page.','反转所有页面的选择状态。')
    tip('clear','Снять все отметки. Обе сохранённые группы останутся доступны.','Clear the current selection on all pages. Both saved groups are kept.','清空所有页面的选择。保留两组已保存的名单。')
    for j in ('1','2'):
        add('save'+j,'Сохранить в '+j,'Save to '+j,'保存到 '+j)
        add('load'+j,'Загрузить '+j,'Load '+j,'读取 '+j)
        tip('save'+j,'Заменить личную группу '+j+' текущим выбором. Нужна хотя бы одна держава.','Replace your group '+j+' with this selection. Select at least one empire.','用当前选择覆盖你的第 '+j+' 组。请至少选择一个帝国。')
        tip('load'+j,'Заменить выбор сохранённой группой '+j+'. Исчезнувшие державы пропускаются. Сначала сохраните группу.','Replace your selection with group '+j+'. Missing empires are skipped. Save a group first.','读取第 '+j+' 组并替换当前选择。跳过已消失的帝国。请先保存一组。')
    add('plus','+  Выбрать','+  Select','+  选择')
    add('minus','§GВыбрано§!   −','§GSelected§!   −','§G已选§!   −')
    add('cpu','§gИИ§!','§gAI§!','§gAI§!')
    add('human','§Gигрок§!','§Gplayer§!','§G玩家§!')
    for n in ('a','b','you','prev','next','prev_tt','next_tt'):add(n,*(['$dtp_b_'+n+'$']*3))
    for j in range(1,11):
        t='[dtp_b_row_'+str(j)+'.GetRealName]'
        add('name'+str(j),*(['   '+t]*3))
        add('hint'+str(j),*[('§Y'+t+'§!\\n'+v) for v in ('Добавить державу в список или убрать её. Выбор A и B сохранится.','Include or exclude this empire. Keeps your A and B selections.','将此帝国加入或移出名单。保留 A 和 B 的选择。')])
    add('tip','Нажмите на имя. Зелёные строки войдут в список.','Click a name. Green rows will be included.','点击名称切换选择。绿色行将列入名单。')
    add('saved','§GГруппа [From.dtp_v_bank] сохранена§!   •   Держав   [From.dtp_v_count]','§GGroup [From.dtp_v_bank] saved§!   •   Empires   [From.dtp_v_count]','§G已保存第 [From.dtp_v_bank] 组§!   •   帝国数   [From.dtp_v_count]')
    add('loaded','§YГруппа [From.dtp_v_bank]§!   •   Доступно держав   [From.dtp_v_count]','§YGroup [From.dtp_v_bank]§!   •   Available empires   [From.dtp_v_count]','§Y第 [From.dtp_v_bank] 组§!   •   可用帝国数   [From.dtp_v_count]')
    add('review','Проверить список   ([From.dtp_v_count])   »','Review selection   ([From.dtp_v_count])   »','核对名单   ([From.dtp_v_count])   »')
    tip('review','Открыть список выбранных держав и параметры действия. Выдача потребует отдельного подтверждения.','Show the selected empires and action settings. A separate confirmation is required to apply.','查看所选帝国及操作参数。需另行确认才会生效。')
    add('reload','[From.dtp_b_first]–[From.dtp_b_last] из [From.dtp_v_pool]   •   Обновить','[From.dtp_b_first]–[From.dtp_b_last] of [From.dtp_v_pool]   •   Refresh','[From.dtp_b_first]–[From.dtp_b_last] / [From.dtp_v_pool]   •   刷新')
    tip('reload','Обновить список держав и вернуться на первую страницу. Сохраняет выбор доступных держав.','Refresh empires and return to page one. Keeps selections for available empires.','刷新并返回第一页。保留仍可用的帝国选择。')
    add('locked','Проверьте права, цель A, количество выбранных держав и наличие сохранённой группы.','Check access, empire A, selected count and saved group availability.','请检查权限、帝国 A、所选数量以及已保存的组。')
    edit.update({
        'dtp_b_refresh':('[From.dtp_b_first]–[From.dtp_b_last] / [From.dtp_b_total]  •  Обновить','[From.dtp_b_first]–[From.dtp_b_last] / [From.dtp_b_total]  •  Refresh','[From.dtp_b_first]–[From.dtp_b_last] / [From.dtp_b_total]  •  刷新'),
        'dtp_b_count':('Получателей   §Y[From.dtp_b_total]§!','Recipients   §Y[From.dtp_b_total]§!','接收方   §Y[From.dtp_b_total]§!'),
        'dtp_b_notice':('Все страницы   •   По одному разу каждой державе из списка. Общей отмены нет.','All pages   •   Once per listed empire. No group undo.','所有页面   •   每个所列帝国仅一次。无法批量撤销。'),
        'dtp_b_empty':('§HСписок пуст. Нажмите «Изменить список».§!','§HNo recipients. Click “Edit recipients”.§!','§H名单为空，请点击“编辑名单”。§!'),
        'dtp_b_stale':('Список открыт другим ведущим. Загрузите свой выбор заново.','Another admin opened the list. Reload your selection.','另一位管理员打开了名单。请重新加载你的选择。'),
        'dtp_b_warning':('§YСостав изменился. Выдачи не было. Проверьте список.§!','§YRecipients changed. Nothing was granted. Review the list.§!','§Y名单已更改，尚未发放。请核对名单。§!'),
        'dtp_u_give_name':('     По списку…','     To group…','     按名单…'),
        'dq1l0w03':('     Группе / мес.','     Group / mo.','     每月发放'),
        'dtp_u_give_tt':('По [From.dtp_amount] каждой державе. Сначала выбраны игроки. Нажмите «Изменить список», чтобы добавить ИИ или исключить державы.','Grant [From.dtp_amount] each. Players are preselected. Edit recipients to add AI or remove empires.','每个帝国获得 [From.dtp_amount]。默认选择玩家，可编辑名单以添加 AI 或移除帝国。'),
        'dtp_u_income_tt':('Доход по [From.dtp_amount] в месяц. Срок в годах — [From.dtp_years], 0 навсегда. Заменяет прежний доход DTP по ресурсу. Состав можно изменить.','Monthly grant of [From.dtp_amount] each. Years — [From.dtp_years], 0 is permanent. Replaces prior DTP income for this resource. Recipients can be edited.','每月发放 [From.dtp_amount]，持续年数为 [From.dtp_years]，0 表示永久。替换该资源原有的 DTP 月收入。可编辑名单。'),
        'dqjkm4nn':('§YЛично A§!   /   По списку','§YA only§!   /   Group','§Y仅 A§!   /   按名单'),
        'dtp_u_name_tt':('Выбрать A для личного бонуса. B служит для передачи. Для нескольких держав нажмите «По списку» в ресурсах.','Choose A for individual bonuses and B for transfers. For multiple empires, use “To group” in Resources.','点击选择 A 接收单独加成，B 用于移交。要选择多个帝国，请在资源中点击“按名单”。')})
    gm={'dqfn3wxs','dqsv6d1g','dqwu95ct','dqv1ekdk'}
    for num,words in zip([120,121,122,123,124,125],[('Ресурсы','Resources','资源'),('Доход','Income','月收入'),('Поддержка','Aid','支援'),('Ремонт флотов','Fleet repair','维修舰队'),('Исследования','Research','研究'),('Технологии','Technologies','科技')]):
        root='dtp_u_log'+str(num)
        for j in range(1,9):
            l[root+'_'+str(j)]=tuple(w+'   •   '+v+' [dtp_log'+str(j)+'_actor.dtp_v_log'+str(j)+']' for w,v in zip(words,['держав','empires','帝国数']))
        dest=l
        dest[root+'_ok']=tuple('   §G'+v+'§!   /   '+w+'   •   '+n+' [From.dtp_v_last]'for v,w,n in zip(['ГОТОВО','DONE','完成'],words,['держав','empires','帝国数']))
    for folder in (m/'localisation').iterdir():
        j=langidx(folder);seen=set()
        def patch(q):
            k,t=q.groups()
            if k in edit:t=edit[k][j]
            elif k in gm:
                extra=['По умолчанию выбраны игроки. Перед подтверждением состав можно изменить.','Players are selected by default. Edit recipients before confirming.','默认选择玩家，可在确认前编辑名单。'][j]
                t=t.split('$dtp_note_humans$')[0].rstrip('\\n')+'\\n'+extra
            elif k=='dqoi186k':t=t.replace('12.4.3','12.5.0')
            else:return q[0]
            seen.add(k);return ' '+k+':0 "'+t+'"'
        for f in folder.glob('*.yml'):
            s=rd(f);q=re.sub(r'(?m)^ (\w+):0 "(.*)"$',patch,s)
            if q!=s:save(f,q)
        assert set(edit)|gm|{'dqoi186k'}==seen,(folder,set(edit)-seen)
    write_strings(m,'dtp_groups',l)
def apply(mods):
    m=mods[0];T=[];F=[]
    page(m,T,F);grants(m,F);locale(m)
    base=layout(m)
    for mod in mods:
        if mod!=m:assert layout(mod)==base
        for f in (mod/'descriptor.mod',mod.parent/(mod.name+'.mod'),mod/'README.txt'):
            if f.is_file():save(f,rd(f).replace('12.4.3','12.5.0'))
    journal(m,base)
    import stability
    stability.apply(mods,T,base)
    save_defs(m,'button_effects',base)
    save_defs(m,'scripted_effects',F)
    save_defs(m,'scripted_triggers',T)
    print(m,'12.5.0 groups',len(base),len(F),len(T))
if __name__=='__main__':apply([Path(p)for p in sys.argv[1:]])

