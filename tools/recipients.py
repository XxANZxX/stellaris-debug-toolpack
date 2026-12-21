#!/usr/bin/env python3
"""DTP 12.4.3. Apply once to fresh 12.4.2 files with both UI layouts.
python3 -B recipients.py dtp_toolpack [dtp_toolpack_uiod]"""
from pathlib import Path
import re,sys,collections
from review42 import rd,save,sub1,block,cv,sv,element,langidx,write_strings
OPS=[('dqruayy8',234),('dq1l0w03',233),('dqnolw5a',363),('dqntpa07',364),('dqjxmfbw',368),('dqhsf0px',370)]
PREFIX='dtp_b_'
def setflag(k):return 'set_country_flag = dtp_b_'+k
def rm(k):return 'remove_country_flag = dtp_b_'+k
def hf(k):return 'has_country_flag = dtp_b_'+k
def fr(x):return 'from = { '+x+' }'
def name(k):return 'dtp_b_'+k
def tr(k):return name(k)+' = yes'
def nt(t):return 'NOT = { '+t+' }'
def at(k,v):return 'event_target:'+k+' = { '+v+' }'
def ex(k):return 'exists = event_target:'+k
def comp(cond,do):return 'if = { limit = { '+cond+' } '+do+' }'
def clear(k):return comp(ex(k),'clear_global_event_target = '+k)
def tab(x):return fr('has_country_flag = dtp_open '+cv('dtp_tab',x))
def kind(i):return fr(cv('dtp_b_kind',i))
def cmd(i):return cv('dtp_u_cmd',i)
def perm(t):return fr('dxcyym2 = { P = '+t+' }')
def send(n):return fr(sv('dtp_u_cmd',n)+' country_event = { id = dtpu.1 }')
def runact(i):return fr(sv('dtp_act',i)+' '+('dyszsbn5 = yes' if i==235 else sv('dtp_dis',1))+' country_event = { id = dtp.29999 }')
def condlist(l):return 'OR = { '+' '.join(l)+' }'
def AND(t):return 'AND = { '+t+' }'
def btn(k,pot,eff='',allow="always = yes"):
    return name(k)+' = {\n    potential = { '+pot+' }\n    allow = { '+allow+' }\n    effect = { '+('hidden_effect = { '+eff+' }' if eff else '')+' }\n}'
def code(k,s):return name(k)+' = {\n    optimize_memory\n    '+s+'\n}'
def save_defs(p,definitions):save(p,'# DTP 12.4.3\n'+'\n\n'.join(definitions)+'\n')
def old_defs(m):
    return {k:(f,b) for f in (m/'common/button_effects').glob('*.txt') for k,b in re.findall(r'(?ms)^(\w+) = (\{.*?^\})',rd(f))}
def replace_blocks(m,old,updates):
    by=collections.defaultdict(dict)
    for k,b in updates.items():by[old[k][0]][k]=b
    for f,changes in by.items():
        t=re.sub(r'(?ms)^(\w+) = (\{.*?^\})',lambda z:z[1]+' = '+changes.get(z[1],z[2]),rd(f))
        save(f,t)
def roster(m,old,upd,T,F):
    # These are the six existing player-wide grant routes. Refuse to build
    # if their real eligibility rules ever diverge from the preview.
    runs='\n'.join(rd(p)for p in (m/'events').glob('dtp_dispatch_*.txt'))
    eligibility='is_ai = no dx0wny0 = yes'
    for k,action in OPS:
        assert re.search(r'dtp_act value = '+str(action)+r' \} \} \}\s+every_country = \{\s*limit = \{ '+eligibility+r' \}',runs),k
    T.extend([code('eligible',eligibility),
              code('owner',ex('dtp_b_reader')+' '+fr('is_same_value = event_target:dtp_b_reader')),
              code('view',tab(18)+' '+fr(hf('wait'))),
              code('live',tr('view')+' '+tr('owner')),
              code('params',fr(' '.join(cv('dtp_'+k,'dtp_u_'+v) for k,v in [('res','r'),('amount','n'),('years','y')]))),
              code('allowed',condlist([AND(fr(cv('dtp_b_kind',2,'<=')+' '+cv('dtp_b_kind',1,'>='))+' '+perm('res')),
                        AND(fr(cv('dtp_b_kind',3,'>=')+' '+cv('dtp_b_kind',6,'<='))+' '+perm('gm'))]))])
    rows=['dtp_b_row_'+str(i) for i in range(1,11)]
    clearrows='\n    '.join(clear(q) for q in rows)
    # One shared display, independent of the empire picker. A different admin
    # invalidates the old reader. Selection and actor data stay per country.
    wipe=clearrows+'''
    '''+clear('dtp_b_a')+'\n    '+clear('dtp_b_b')+'\n    '+clear('dtp_b_reader')+'''
    every_country = {
        limit = { has_country_flag = dtp_b_member }
        remove_country_flag = dtp_b_member
    }'''
    # Country scope, including a navigation path that doesn't have a from scope.
    F.append(code('leave','''if = {
        limit = { has_country_flag = dtp_b_wait }
        if = {
            limit = { exists = event_target:dtp_b_reader is_same_value = event_target:dtp_b_reader }
            '''+wipe.replace('\n','\n        ')+'''
        }
        if = {
            limit = { check_variable = { which = dtp_tab value = 18 } }
            set_variable = { which = dtp_tab value = dtp_b_return }
        }
        remove_country_flag = dtp_b_wait
        remove_country_flag = dtp_b_changed
        set_variable = { which = dtp_b_kind value = 0 }
    }'''))
    visit='\n            '.join(('if' if j==1 else 'else_if')+' = { limit = { '+fr(cv('dtp_b_at',j))+' } save_global_event_target_as = '+target+' }' for j,target in enumerate(rows,1))
    # Take the roster and render page one in a single pass. Paging checks
    # membership before allowing the new page to become the active list.
    F.append(code('list',clearrows+'''
    from = {
        set_variable = { which = dtp_b_at value = 0 }
        subtract_variable = { which = dtp_b_at value = dtp_b_skip }
    }
    every_country = {
        if = {
            limit = { dtp_b_eligible = yes }
            set_country_flag = dtp_b_member
            from = { change_variable = { which = dtp_b_at value = 1 } }
            if = {
                limit = { from = { check_variable = { which = dtp_b_at value > 0 } check_variable = { which = dtp_b_at value <= 10 } } }
                '''+visit+'''
            }
        }
        else_if = { limit = { has_country_flag = dtp_b_member } remove_country_flag = dtp_b_member }
    }
    from = {
        set_variable = { which = dtp_b_total value = dtp_b_at }
        change_variable = { which = dtp_b_total value = dtp_b_skip }
        set_variable = { which = dtp_b_first value = dtp_b_skip }
        change_variable = { which = dtp_b_first value = 1 }
        if = { limit = { check_variable = { which = dtp_b_total value = 0 } } set_variable = { which = dtp_b_first value = 0 } }
        set_variable = { which = dtp_b_last value = dtp_b_skip }
        change_variable = { which = dtp_b_last value = 10 }
        if = { limit = { check_variable = { which = dtp_b_at value < 10 } } set_variable = { which = dtp_b_last value = dtp_b_total } }
    }'''))
    F.append(code('snapshot',clear('dtp_b_reader')+'\n    '+clear('dtp_b_a')+'\n    '+clear('dtp_b_b')+'''
    from = {
        save_global_event_target_as = dtp_b_reader
        set_variable = { which = dtp_b_skip value = 0 }
    }
    if = { limit = { exists = event_target:dtp_t } event_target:dtp_t = { save_global_event_target_as = dtp_b_a } }
    if = { limit = { exists = event_target:dtp_r } event_target:dtp_r = { save_global_event_target_as = dtp_b_b } }
    dtp_b_list = yes'''))
    # Same head count alone is insufficient. Verify membership as well, including
    # join/leave swaps and a disappeared empire that no longer gets iterated.
    F.append(code('verify','''from = {
        set_variable = { which = dtp_b_now value = 0 }
        remove_country_flag = dtp_b_changed
    }
    every_country = {
        limit = { dtp_b_eligible = yes }
        from = { change_variable = { which = dtp_b_now value = 1 } }
        if = {
            limit = { NOT = { has_country_flag = dtp_b_member } }
            from = { set_country_flag = dtp_b_changed }
        }
    }
    if = {
        limit = { from = { NOT = { check_variable = { which = dtp_b_now value = dtp_b_total } } } }
        from = { set_country_flag = dtp_b_changed }
    }'''))
    for i,(k,action) in enumerate(OPS,1):
        orig=old[k][1]
        if i<=2:
            assert re.search(r'dtp_u_cmd\s+value = '+str(81+i),orig)
            orig=orig[:orig.index('potential =')]+'potential = { dzib4kof = yes }\n    '+orig[orig.index('allow ='):]
        else:
            assert re.search(r'dtp_act\s+value = '+str(action),orig)
            orig=orig[:orig.index('\n\teffect =')]+'\n    effect = { hidden_effect = { '+send(81+i)+' } }\n}'
        upd[k]=orig
    # Navigation and close clear the same snapshot with no periodic handler.
    p=m/'common/scripted_effects/dtp_scripted_effects.txt';t=rd(p)
    part=block(t,'dtp_disarm')
    updated=sub1(part,'remove_country_flag = dtp_u_give','if = { limit = { has_country_flag = dtp_b_wait } dtp_b_leave = yes }\n        remove_country_flag = dtp_u_give')
    save(p,sub1(t,part,updated))
    p=m/'common/scripted_effects/dtp_scripted_effects_03.txt';t=rd(p)
    part=block(t,'dtp_vsync')
    updated=sub1(part,'optimize_memory','''optimize_memory
    if = {
        limit = {
            has_country_flag = dtp_b_wait
            OR = { NOT = { has_country_flag = dtp_open } NOT = { check_variable = { which = dtp_tab value = 18 } } }
        }
        dtp_b_leave = yes
    }''')
    save(p,sub1(t,part,updated))
    # All operations still use their original actions, journal and permission
    # checks. Opening a preview never runs the original dispatcher.
    p=m/'events/dtp_workshop.txt';t=rd(p)
    start=t.index('\n\t\telse_if = {\n\t\t\tlimit = { '+cmd(82)+' }')
    end=t.index('\n\t\telse_if = {\n\t\t\tlimit = { '+cmd(28)+' }',start)
    before,after=t[:start],t[end:]
    before=sub1(before,cmd(93),'\n                        '.join(cmd(i) for i in [93,94,95,96,97,100,101,102,103]))
    assert after.count(cmd(93))==2
    # Confirmations disarm explicitly after validation. Skip the extra log entry.
    after=after.replace(cmd(92)+'\n\t\t\t\t\t'+cmd(93),'',1)
    after=sub1(after,cmd(93),'\n                        '.join(cmd(i)for i in [93,94,95,96,97]))
    branches=[]
    def route(c,cond,eff,otherwise=''):
        branches.append('''
        else_if = {
            limit = { '''+cmd(c)+''' }
            if = {
                limit = { '''+cond+''' }
                '''+eff+'''
            }'''+('\n            else = { '+otherwise+' }' if otherwise else '')+'''
        }''')
    for i,(k,action) in enumerate(OPS,1):
        source=3 if i<=2 else 16
        pre=(tab(3)+' '+perm('res')) if source==3 else 'dzt8ky0d = yes '+perm('gm')
        snap=' '.join(sv('dtp_u_'+v,'dtp_'+n)for n,v in [('res','r'),('amount','n'),('years','y')]) if i<=2 else ''
        route(81+i,pre,fr(' '.join([sv('dtp_b_kind',i),sv('dtp_b_return',source),sv('dtp_tab',18),setflag('wait'),rm('changed'),snap]))+'\n                dtp_b_snapshot = yes')
        valid=tr('live')+' '+kind(i)+' '+tr('allowed')+' '+fr(cv('dtp_b_total',0,'>'))+(' '+tr('params') if i<=2 else '')
        go=fr('dtp_b_leave = yes')+' '+runact(action)
        route(91+i,valid,'''dtp_b_verify = yes
                if = {
                    limit = { from = { has_country_flag = dtp_b_changed } }
                    dtp_b_snapshot = yes
                }
                else = { '''+go+' }',fr('if = { limit = { has_country_flag = dtp_b_wait } dtp_b_leave = yes }'))
    for j in (0,1):
        rule=cv('dtp_b_at',10,'>') if j else cv('dtp_b_skip',0,'>')
        q=('change_variable' if j else 'subtract_variable')+' = { which = dtp_b_skip value = 10 }'
        route(100+j,tr('live')+' '+tr('allowed')+' '+fr(rule),'''dtp_b_verify = yes
                if = { limit = { from = { has_country_flag = dtp_b_changed } } dtp_b_snapshot = yes }
                else = { '''+fr(q)+' dtp_b_list = yes }')
    route(102,tr('view')+' '+tr('allowed'),fr(rm('changed'))+' dtp_b_snapshot = yes')
    route(103,tr('view'),fr('dtp_b_leave = yes'))
    save(p,before+''.join(branches)+after)


def layout(m,old,upd,T,buttons,strings,base_mod=None):
    p=m/'interface/dtp_planet_editor.gui'
    text=rd(p)
    u,tail=text.split('name = "dtp_marks_grip"')
    raw={re.search(r'name="(\w+)"',l)[1]:l for l in u.splitlines() if 'effectbuttonType={' in l}
    def rect(l):return list(map(int,re.findall(r'[xy]=(-?\d+)',l)[:4]))
    compact=rect(raw['dqfgfr6d'])[1]==625
    assert rect(raw['dqfgfr6d'])[1] in (625,718)
    def yy(k):return (56+round((k-56)*.86)) if compact else k
    def box(y,h):return yy(y),yy(y+h)-yy(y)
    layers=[];fresh={}
    def change(k,l):
        nonlocal u
        u=sub1(u,raw[k],l)
    def button(k,pot,eff='',allow="always = yes"):
        val=btn(k,pot,eff,allow)
        assert k not in fresh or fresh[k]==val
        fresh[k]=val
    def paint(n,x,y,w,h,style,bt='',tt='',fx='',passive=True,align=False,grid=True):
        if grid:y,h=box(y,h)
        l=element(name(n),x,y,w,h,style,bt,tt,fx or name(n),passive)
        if align:l=l[:-1]+' format=left}'
        layers.append(l)
    def label(n,x,y,w,h,style,key,show,align=False):
        button(n,show);paint(n,x,y,w,h,style,key,align=align)
    # The full outline follows the exact same row and personal conditions as
    # the active A/B chips. Reuse an existing button effect for A to avoid
    # dispatching an action on a click through the decorative outline.
    a=sorted((n for n,l in raw.items() if 'buttonText="dq0r6jqx"' in l),key=lambda n:rect(raw[n])[1])
    b=sorted((n for n,l in raw.items() if 'buttonText="dq08lylp"' in l),key=lambda n:rect(raw[n])[1])
    assert len(a)==len(b)==10
    for j,(aa,bb) in enumerate(zip(a,b),1):
        xa,y,wa,h=rect(raw[aa]);assert rect(raw[bb])[1]==y
        assert xa==-46 and wa==120
        # The B column is teal. If A and B are identical both chips remain
        # visible, with just one amber frame around the empire's name.
        change(bb,raw[bb].replace('GFX_dtp_btn_on','GFX_dtp_btn_go'))
        paint('line_a'+str(j),-668,y,616,h,'sy',fx=aa,grid=False)
        getpot=lambda k:' '.join(old[k][1].split('potential = {',1)[1].split('allow =')[0].strip()[:-1].split())
        pa,pb=getpot(aa),getpot(bb)
        assert 'dtp_u_current = yes' in pa and ex('dtp_cl_'+str(j)) in pb
        atr=re.search(r'(dw\w+) = yes',pa)[1]
        k='line_b'+str(j)
        button(k,pb+' '+nt(atr+' = yes'))
        paint(k,-668,y,616,h,'sg',grid=False)
    # Each empire name has a consistent inset and a tooltip with the full
    # name. An AI can still receive a personal grant when selected as A.
    name_rows=0
    for k,line in raw.items():
        if 'tooltipText="dtp_u_name_tt"' not in line:continue
        potential=old[k][1].split('allow =')[0]
        dest=re.search(r'event_target:dtp_cl_(\d+)',potential)[1]
        tooltip='picker'+dest
        strings[name(tooltip)]=('§Y[dtp_cl_'+dest+'.GetRealName]§!\\n$dtp_u_name_tt$',)*3
        change(k,line.replace('tooltipText="dtp_u_name_tt"','tooltipText="'+name(tooltip)+'"'))
        name_rows+=1
        if 'has_country_flag = dtp_host' in potential and 'is_ai =' not in potential:
            upd[k]=sub1(old[k][1],'has_country_flag = dtp_host','is_ai = no has_country_flag = dtp_host')
    assert name_rows==30
    # Single recipient and transfer labels, backed by the real active slots.
    # Preserve the species in the tooltip and preserve the original A/B names.
    base={k:v for f in ((base_mod or m)/'localisation/english').glob('*.yml') for k,v in re.findall(r'(?m)^ (\w+):0 "(.*)"$',rd(f))}
    nrole=0
    for k,l in raw.items():
        x,y,w,h=rect(l)
        if x!=-620 or w not in [213,376] or 'buttonText=' not in l:continue
        key=re.search(r'buttonText="(\w+)"',l)[1]
        if not re.search(r'dtp_tc_\d+\.GetSpeciesName',base[key]):continue
        use='primary' if w==213 else 'single'
        ll=l.replace('buttonText="'+key+'"','buttonText="'+name(use)+'" tooltipText="'+key+'"')
        assert ll.count('tooltipText=')==1
        change(k,ll);nrole+=1
    assert nrole==32,nrole
    # Same-target state uses a single exact test for this player's two slots.
    match=condlist([AND(fr(cv('dtp_pidx',i))+' '+ex('dtp_tc_'+str(i))+' '+ex('dtp_rcp_'+str(i))+' '+at('dtp_tc_'+str(i),'is_same_value = event_target:dtp_rcp_'+str(i)))for i in range(1,17)])
    T.append(code('same',match))
    T.append(code('selected',condlist([AND(fr(cv('dtp_pidx',i))+' '+ex('dtp_tc_'+str(i)))for i in range(1,17)])))
    for j in range(1,17):
        target='dtp_tc_'+str(j)
        k='recipient'+str(j)
        strings[name(k)]=tuple(title+'   §Y['+target+'.GetRealName]§!' for title in ('Бонус получит','Bonus recipient   »','加成接收方   »'))
        button(k,tab(2)+' '+fr(cv('dtp_pidx',j))+' '+ex(target)+' '+nt(tr('same')))
        el=element(name(k),-668,yy(668),477,yy(705)-yy(668),'card',name(k),name(k),name(k),False)
        layers.append(el.replace(' clicksound=interface}','}'))
    label('roles',-668,668,477,37,'card',name('missing_empire'),tab(2)+' '+nt(tr('selected')))
    label('both',-668,668,477,37,'card',name('both'),tab(2)+' '+tr('same'))
    for k,x,w,act in [('bonus',-185,190,235),('stock',11,187,5)]:
        button(k,tab(2),comp(tab(2)+' '+tr('selected'),runact(act)),
               'custom_tooltip = { fail_text = dtp_need_tc dtp_b_selected = yes }')
        paint(k,x,668,w,37,'btn_win' if act==235 else 'btn',name(k),name(k+'_tt'),passive=False)
    # On modifier pages the three scopes can have different owners. The line
    # above fleet actions uses the selected fleet itself, regardless of current A.
    for k in ('dqa6rctm','dqc0jvpj','dqrhtbp6','dqc3gve1','dqwcvrve'):
        l=raw[k];change(k,l[:-1]+' format=left}' if 'format=' not in l else l)
    for typ,tag in [('empire','tc'),('world','tp'),('fleet','tf')]:
        for i in range(1,17):
            target='dtp_'+tag+'_'+str(i)
            options=[('id','', '§Y['+target+'.GetRealName]§!')] if tag=='tc' else [
              ('own','exists = owner','§Y['+target+'.GetName]§!   §g•§!   ['+target+'.Owner.GetRealName]'),
              ('free',nt('exists = owner'),'§Y['+target+'.GetName]§!   §g•§!   $dtp_b_free$')]
            for role,rule,string in options+[('none','', '$dtp_b_missing_'+typ+'$')]:
                pot=tab(4)+' '+fr(cv('dtp_pidx',i))+' '+(nt(ex(target)) if role=='none' else ex(target))
                if rule:pot+=' '+at(target,rule)
                key=typ+str(i)+'_'+role
                if role!='none':strings[name(key)]=(string,)*3
                for page,ctrl in enumerate({'tc':('dqa6rctm','dqrhtbp6'),'tp':('dqc0jvpj','dqc3gve1'),'tf':('dqwcvrve',)}[tag]):
                    show=pot+' '+fr(cv('dtp_modpage',2) if page else nt(cv('dtp_modpage',2)))
                    alias=key+'_'+str(page)
                    button(alias,show)
                    x,y,w,h=rect(raw[ctrl])
                    paint(alias,-497,y,414,h,'label',name(key) if role!='none' else name('missing_'+typ),grid=False)
    # Existing action names and colors stay associated with their original
    # dispatchers. The player gets a preview on a separate internal page.
    live=tr('live');view=tr('view')
    button('head',view)
    paint('head',-668,106,866,40,'band')
    paint('title',-653,111,486,30,'label',name('title'),fx=name('head'),align=True)
    label('count',-166,111,354,30,'label',name('count'),live)
    button('info',live)
    paint('info',-668,152,866,60,'card')
    for i in range(1,7):
        show=live+' '+kind(i)
        label('purpose'+str(i),-656,154,840,27,'label',name('purpose'+str(i)),show,True)
        if i>=3:label('detail'+str(i),-656,181,840,27,'label',name('detail'+str(i)),show,True)
    # Use the same £resource£ tokens and resource labels as the selector.
    for i in range(1,20):
        label('res'+str(i),-656,181,840,27,'label',name('res'+str(i)),live+' '+fr(cv('dtp_b_kind',2,'<=')+' '+cv('dtp_u_r',i)),True)
    for j in range(1,11):
        y=221+(j-1)*34;target='dtp_b_row_'+str(j)
        scope=live+' '+ex(target)
        key='row'+str(j)
        strings[name(key)]=('   ['+target+'.GetRealName]',)*3
        button(key,scope)
        paint('rowbg'+str(j),-668,y,866,30,'card',fx=name(key))
        # Names have their own hover text to make long names readable.
        el=element(name(key),-662,yy(y),532,yy(y+30)-yy(y),'label',name(key),name(key),name(key),False)
        layers.append(el.replace(' clicksound=interface}',' format=left}'))
        paint('yes'+str(j),66,y+2,126,26,'btn_go',name('yes'),fx=name(key))
        for alias,x,w,check,keytext in [
            ('you',-124,78,at(target,'is_same_value = from'),name('you')),
            ('aa',-36,41,ex('dtp_b_a')+' '+at(target,'is_same_value = event_target:dtp_b_a'),name('a')),
            ('bb',13,41,ex('dtp_b_b')+' '+at(target,'is_same_value = event_target:dtp_b_b'),name('b'))]:
            label(alias+str(j),x,y+2,w,26,'btn_on' if alias=='aa' else 'label',keytext,scope+' '+check)
    label('empty',-668,245,866,48,'card',name('empty'),live+' '+fr(cv('dtp_b_total',0)))
    for k,x,w,cmdid,check in [
        ('prev',-668,168,100,cv('dtp_b_skip',0,'>')),('refresh',-493,516,102,''),('next',30,168,101,cv('dtp_b_at',10,'>'))]:
        button(k,live,send(cmdid),fr(check) if check else 'always = yes')
        paint(k,x,570,w,32,'btn_key' if check else 'btn',name(k),name(k+'_tt'),passive=False)
    label('notice',-668,610,866,35,'label',name('notice'),live+' '+fr(nt(hf('changed'))))
    label('warning',-668,610,866,35,'btn_warn',name('warning'),live+' '+fr(hf('changed')))
    stale=view+' '+nt(tr('owner'))
    label('stale',-668,215,866,50,'card',name('stale'),stale)
    button('recover',stale,send(102),tr('allowed'))
    paint('recover',-516,284,562,40,'btn_go',name('recover'),name('refresh_tt'),passive=False)
    button('cancel',view,send(103))
    paint('cancel',-668,657,246,44,'btn',name('cancel'),name('cancel_tt'),passive=False)
    for i in range(1,7):
        alias='ok'+str(i)
        show=live+' '+kind(i)
        allow='custom_tooltip = { fail_text = dtp_b_invalid '+tr('allowed')+' '+fr(cv('dtp_b_total',0,'>'))+(' '+tr('params') if i<=2 else '')+' }'
        if i<=2:
            k='dtp_u_mass'+str(i+1)
            upd[k]=btn(alias,show,send(91+i),allow).split(' = ',1)[1]
            change(k,element(k,-410,yy(657),608,yy(701)-yy(657),'btn_go',name(alias),name(alias+'_tt')))
        else:
            button(alias,show,send(91+i),allow)
            paint(alias,-410,657,608,44,'btn_go' if i in (3,4) else 'btn_warn',name(alias),name(alias+'_tt'),passive=False)
    # Keep the new controls inside the main dropdown, before its closing brace.
    anchor=next(l for l in u.splitlines() if l.startswith('effectbuttonType={name="dtp_o_close"'))
    u=sub1(u,anchor,anchor+'\n'+'\n'.join(layers))
    assert all(l.count('{')==l.count('}') for l in layers)
    buttons.update(fresh)
    save(p,u+'name = "dtp_marks_grip"'+tail)


def language(m):
    l={}
    def add(key,a,b,c):l[name(key)]=(a,b,c)
    add('primary','§YA§!  •  личные бонусы','§YA§!  •  individual bonuses','§YA§!  •  单独加成')
    add('single','§YA§!  •  получатель личных бонусов','§YA§!  •  individual bonus recipient','§YA§!  •  单独加成的接收方')
    add('both','§YA и B совпадают§!    •    Бонус выдаётся один раз','§YA and B match§!    •    One bonus, no duplicates','§YA 与 B 是同一帝国§!    •    加成仅发放一次')
    add('bonus','Бонусы A  »','Bonuses for A  »','A 的加成  »')
    add('bonus_tt','Открыть модификаторы выбранной державы A. Выберите нужный эффект в редакторе.','Open empire A’s modifiers. Choose the bonus or penalty in the editor.','打开帝国 A 的修正面板，然后选择要添加的加成或惩罚。')
    add('stock','Ресурсы A  »','Resources for A  »','A 的资源  »')
    add('stock_tt','Открыть ресурсы державы A. Перед массовой выдачей появится список игроков.','Open A’s resources. Group grants show a recipient list first.','打开帝国 A 的资源面板。批量发放前会显示接收方列表。')
    add('missing_empire','§HНазначьте A в списке держав§!','§HSelect A in the empire list§!','§H请在帝国列表中指定 A§!')
    add('missing_world','§HВыберите планету в её окне§!','§HSelect a planet in its window§!','§H请在行星窗口选择行星§!')
    add('missing_fleet','§HВыберите флот в его окне§!','§HSelect a fleet in its window§!','§H请在舰队窗口选择舰队§!')
    add('free','нет владельца','unowned','无主')
    add('title','§YКТО ПОЛУЧИТ БОНУС§!','§YBONUS RECIPIENTS§!','§Y加成接收方§!')
    add('count','Держав игроков   §Y[From.dtp_b_total]§!','Player empires   §Y[From.dtp_b_total]§!','玩家帝国数   §Y[From.dtp_b_total]§!')
    add('yes','§GПолучит§!','§GIncluded§!','§G将获得§!')
    add('a','§YA§!','§YA§!','§YA§!')
    add('b','§BB§!','§BB§!','§BB§!')
    add('you','§YВы§!','§YYou§!','§Y你§!')
    add('purpose1','§YРазовая выдача§!     Каждой державе из списка','§YOne-time grant§!     Each listed empire receives','§Y一次性发放§!     以下每个帝国都将获得')
    add('purpose2','§YДоход в месяц§!    Срок в годах   §Y[From.dtp_u_y]§!    §g0 = навсегда§!','§YMonthly income§!    Years   §Y[From.dtp_u_y]§!    §g0 = permanent§!','§Y每月收入§!    持续 §Y[From.dtp_u_y]§! 年    §g0 = 永久§!')
    add('purpose3','§YПакет поддержки§!    Каждой державе из списка','§YAid package§!    Each listed empire receives','§Y支援包§!    以下每个帝国都将获得')
    pack='£energy£ 5000      £minerals£ 5000      £alloys£ 2000      £influence£ 300      £unity£ 1000'
    add('detail3',pack,pack,pack)
    add('purpose4','§YРемонт флотов§!','§YFleet repairs§!','§Y维修舰队§!')
    add('detail4','Полный ремонт всех флотов указанных держав.','Fully repair all fleets of the listed empires.','完全修复所列帝国的全部舰队。')
    add('purpose5','§YЗавершить текущие исследования§!','§YFinish current research§!','§Y完成当前研究§!')
    add('detail5','Завершить все активные исследования у каждой указанной державы.','Finish all research currently in progress for every listed empire.','完成所列帝国当前正在进行的所有研究。')
    add('purpose6','§YВыдать все доступные технологии§!','§YGrant all available technologies§!','§Y授予全部可用科技§!')
    add('detail6','Набор технологий зависит от каждой державы. Общей отмены нет.','Each empire gets the technologies available to it. No group undo.','各帝国获得其可用科技。无法批量撤销。')
    for j,triple in enumerate([('Выдать всем из списка','Grant to all listed','发放给所列帝国'),('Назначить доход всем из списка','Apply income to all listed','为所列帝国设定月收入'),('Выдать пакеты всем из списка','Give aid to all listed','向所列帝国发放支援包'),('Отремонтировать флоты у всех','Repair fleets for all listed','维修所列帝国的全部舰队'),('Завершить исследования у всех','Finish research for all listed','完成所列帝国的当前研究'),('Выдать технологии всем из списка','Grant technologies to all listed','向所列帝国授予科技')],1):
        add('ok'+str(j),*[s+'   ([From.dtp_b_total])' for s in triple])
        l[name('ok'+str(j)+'_tt')]=('Применить ко всем державам на всех страницах. Состав и права будут проверены повторно.','Apply to all listed empires across every page. The roster and permissions will be checked again.','对所有页面上的全部帝国生效。确认时将再次检查名单和权限。')
    add('notice','Все страницы    •    Только игроки    •    Каждая держава получит бонус один раз.','All pages    •    Players only    •    Each empire receives the bonus once.','所有页面    •    仅限玩家    •    每个帝国只获得一次加成。')
    add('warning','§YСостав изменился. Выдачи не было. Проверьте обновлённый список.§!','§YRoster changed. Nothing was granted. Review the updated list.§!','§Y名单已更改，尚未发放。请核对更新后的名单。§!')
    add('stale','Другой ведущий открыл список. Загрузите своих получателей заново.','Another admin opened a list. Reload your recipients to continue.','另一位管理员打开了名单。请重新加载你的接收方。')
    add('recover','Загрузить мой список','Reload my recipients','重新加载我的接收方')
    add('empty','§HНет подходящих держав игроков. Выдача недоступна.§!','§HNo eligible player empires. Grant unavailable.§!','§H没有符合条件的玩家帝国，无法发放。§!')
    add('invalid','Проверьте права, состав игроков и параметры. Вернитесь назад и откройте список заново.','Check permissions, recipients and settings. Go back and reopen this list.','请检查权限、名单和参数。返回后重新打开列表。')
    add('cancel','Отмена','Cancel','取消')
    add('cancel_tt','Вернуться к исходному разделу без выдачи. Выбор A и B сохранится.','Go back without granting anything. Keep A and B selected.','返回原面板，不发放任何内容。保留 A 和 B 的选择。')
    add('prev','<  Назад','<  Previous','<  上一页')
    add('next','Далее  >','Next  >','下一页  >')
    add('prev_tt','Показать предыдущих получателей.','Show previous recipients.','查看上一页接收方。')
    add('next_tt','Показать следующих получателей.','Show more recipients.','查看下一页接收方。')
    add('refresh','[From.dtp_b_first]–[From.dtp_b_last] из [From.dtp_b_total]     •     Обновить','[From.dtp_b_first]–[From.dtp_b_last] of [From.dtp_b_total]     •     Refresh','[From.dtp_b_first]–[From.dtp_b_last] / [From.dtp_b_total]     •     刷新')
    add('refresh_tt','Собрать список заново и перейти на первую страницу. Никому ничего не выдаётся.','Rebuild the list and return to page one. Nothing is granted.','刷新名单并返回第一页，不发放任何内容。')
    from native_icons import RESOURCE
    keys='dq2wy3ep dq4xoqd7 dqah2lkv dqg9wr2e dq03btk3 dq44p0gd dqb4pbe0 dqlyrnx4 dqc7qoj6 dq232o89 dqh21r2k dqc5l0gy dq5vpccn dq1zgl1a dqdf0657 dq9oyc51 dq1hx9of dq6jr166 dqqt1v7c'.split()
    for i,(icon,k) in enumerate(zip(RESOURCE,keys),1):
        txt=('£'+icon+'£   ' if icon!='nanites' else '')+'$'+k+'$     §Y+[From.dtp_u_n]§!'
        add('res'+str(i),txt,txt,txt)
    return l
def existing(m):
    labels={}
    def edit(key,*words):labels[key]=words
    edit('dqdqz4w5','§YA§!  •  бонусы державы      §BB§!  •  передача владений','§YA§!  •  empire bonuses      §BB§!  •  transfer recipient','§YA§!  •  帝国加成      §BB§!  •  移交接收方')
    edit('dqsfqspe','§BB§!  •  передача и дипломатия','§BB§!  •  transfers and diplomacy','§BB§!  •  移交与外交')
    edit('dq1ppqvp','Выбрать A','Select A','选为 A')
    edit('dqhr67c9','Выбрать B','Select B','选为 B')
    edit('dq0r6jqx','§YA • Бонусы§!','§YA • Bonuses§!','§YA • 加成§!')
    edit('dq08lylp','§BB • Передача§!','§BB • Transfer§!','§BB • 移交§!')
    edit('dq4e1gd3','Эта держава выбрана как A. Она получает индивидуальные бонусы и ресурсы.','Selected as A. This empire receives individual empire bonuses and resources.','已选为 A。此帝国接收单独发放的帝国加成和资源。')
    edit('dq8mld47','B получает передаваемые владения. Индивидуальные бонусы получает A.','B receives transfers. Individual empire bonuses go to A.','B 接收移交的资产。单独发放的帝国加成给予 A。')
    edit('dq5lol9l','Выбрать эту державу для личных бонусов и ресурсов. Предыдущая цель A будет заменена.','Select this empire for individual bonuses and resources. Replaces the previous A.','将此帝国设为单独加成和资源的接收方，替换原来的 A。')
    edit('dq0apguo','Назначить B для передачи владений и дипломатии. Цель личных бонусов останется прежней.','Choose B for transfers and diplomacy. The individual bonus target stays the same.','将其设为 B，用于移交和外交。单独加成的目标保持不变。')
    edit('dtp_u_name_tt','Нажмите на имя, чтобы выбрать A для личных бонусов. Для передачи выберите B справа. Команды «Всем» охватывают державы игроков. ИИ можно выдать личный бонус через A.','Click the name to select A for individual bonuses. Choose B on the right for transfers. Group grants go to player empires. Select an AI as A to grant it an individual bonus.','点击名称选择 A 以接收单独加成。用右侧按钮选择 B 以接收移交。批量发放适用于玩家帝国。要给 AI 单独发放加成，请将其设为 A。')
    edit('dtp_u_swap_tt','Поменять A и B местами. Следующий бонус державы получит новая A. Уже выданные эффекты останутся на месте.','Swap A and B. Future empire bonuses go to the new A. Existing effects stay in place.','交换 A 与 B。之后的帝国加成给予新的 A，已生效的加成保持不变。')
    edit('dqjkm4nn','§YЛично A§!   /   Всем игрокам','§YA only§!   /   All players','§Y仅 A§!   /   名单内所有玩家')
    edit('dqtdma1d','§YТОЛЬКО A§!    Действие с запасом   •   §Y[From.dtp_amount]§!','§YA ONLY§!    Stockpile   •   §Y[From.dtp_amount]§!','§Y仅 A§!    库存   •   §Y[From.dtp_amount]§!')
    edit('dqsdfzvt','§YДОХОД§!    Первые 3 кнопки для A   •   Лет   §Y[From.dtp_years]§!   §g0 = навсегда§!','§YINCOME§!    First 3 actions for A    •   Years   §Y[From.dtp_years]§!   §g0 = permanent§!','§Y月收入§!    前三个按钮仅对 A 生效   •   §Y[From.dtp_years]§! 年   §g0 = 永久§!')
    edit('dtp_u_give_name','     Всем игрокам…','     All players…','     所有玩家…')
    edit('dq1l0w03','     Всем / мес.…','     All / month…','     全体每月…')
    edit('dtp_u_give_tt','Показать список держав игроков. По [From.dtp_amount] каждой после подтверждения. ИИ исключён.','Preview player empires. Each gets [From.dtp_amount] after confirmation. AI is excluded.','预览接收方名单。确认后每个玩家帝国获得 [From.dtp_amount]，不包括 AI。')
    edit('dtp_u_income_tt','Показать список держав игроков. Каждой по [From.dtp_amount] в месяц на [From.dtp_years] лет. 0 — навсегда. Заменит прошлый доход от DTP по этому ресурсу.','Preview player empires. Each gets [From.dtp_amount] per month for [From.dtp_years] years. 0 is permanent. Replaces the previous DTP income for this resource.','预览玩家帝国。每个帝国每月获得 [From.dtp_amount]，持续 [From.dtp_years] 年。0 表示永久。会替换该资源原有的 DTP 月收入。')
    for k in ('dqa6rctm','dqrhtbp6'):edit(k,'     Держава A  »','     Empire A  »','     帝国 A  »')
    for k in ('dqc0jvpj','dqc3gve1'):edit(k,'     Планета  »','     Planet  »','     行星  »')
    edit('dqwcvrve','   §YФлот  •  владелец§!','   §YFleet  •  owner§!','   §Y舰队  •  所有者§!')
    edit('dtp_u_mod_help','Бонусы флота действуют только на указанный выше флот.','Fleet bonuses affect only the fleet named above.','舰队加成仅作用于上方所列的舰队。')
    edit('dqe9m2p9','§YТолько держава A§!','§YEmpire A only§!','§Y仅帝国 A§!')
    edit('dqtdel04','§YТолько выбранная планета§!','§YSelected planet only§!','§Y仅选中的行星§!')
    gm={'dqfn3wxs','dqsv6d1g','dqwu95ct','dqv1ekdk'}
    for folder in (m/'localisation').iterdir():
        j=langidx(folder)
        seen=set()
        def patch(q):
            key,txt=q.groups()
            if key in labels:txt=labels[key][j]
            elif re.match(r'^\[dtp_cl_\d+\.GetRealName\]',txt):
                if txt.endswith(']'):txt+=(' §g(ИИ)§!',' §g(AI)§!',' §g（AI）§!')[j]
                return ' '+key+':0 "   '+txt+'"'
            elif key in gm:txt+=['\\nОткроется список получателей. Выдача после подтверждения.','\\nReview the recipient list before confirming.','\\n先核对接收方名单，确认后生效。'][j]
            elif key=='dqoi186k':txt=txt.replace('12.4.2','12.4.3')
            else:return q[0]
            seen.add(key)
            return ' '+key+':0 "'+txt+'"'
        for f in folder.glob('*.yml'):
            t=rd(f);s=re.sub(r'(?m)^ (\w+):0 "(.*)"$',patch,t)
            if s!=t:save(f,s)
        assert seen==set(labels)|gm|{'dqoi186k'}, (folder,set(labels)-seen)
def apply(mods):
    m=mods[0]
    old=old_defs(m);upd={};T=[];F=[];buttons={};strings=language(m)
    roster(m,old,upd,T,F)
    for mod in mods:
        if mod==m:layout(m,old,upd,T,buttons,strings)
        else:
            t2=[];b2={};l2={};u2={}
            # UIOD has no independent text files. Use the same input labels as the base.
            layout(mod,old,u2,t2,b2,l2,m)
            assert all(buttons[k]==v for k,v in b2.items()) and all(upd[k]==v for k,v in u2.items())
        for f in (mod/'descriptor.mod',mod.parent/(mod.name+'.mod'),mod/'README.txt'):
            if f.is_file():save(f,rd(f).replace('12.4.2','12.4.3'))
    replace_blocks(m,old,upd)
    write_strings(m,'dtp_recipients',strings)
    existing(m)
    for folder,data in [('button_effects',buttons.values()),('scripted_effects',F),('scripted_triggers',T)]:
        save_defs(m/'common'/folder/'dtp_recipients.txt',list(data))
    print(len(buttons),'recipient controls;',len(strings),'new keys per language')
if __name__=='__main__':apply([Path(p)for p in sys.argv[1:]])

