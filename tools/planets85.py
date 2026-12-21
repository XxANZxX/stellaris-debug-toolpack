#!/usr/bin/env python3
"""DTP 12.8.5. Run on a clean 12.8.4 tree after memory84.py.
Only the operator's current page has persistent targets. FROM is the human operator,
both for maingui and for event options called with scopes = { from = this }.
"""
from pathlib import Path
import re,sys,json
from review42 import rd,save,sub1,block,cv,sv,element,langidx,write_strings
from gifts70 import fr,cond,choice,OR,AND,inv,define
OLD='12.8.4'
V='12.8.5'
N=8
seats=range(1,17)
rows=range(1,N+1)
def join(*a):return ' '.join(v for v in a if v)
def w(k):return 'dtp_w_'+k
def val(k,v,op='='):return cv(w(k),v,op)
def setv(k,v):return sv(w(k),v)
def inc(k,v=1):return 'change_variable = { which = '+w(k)+' value = '+str(v)+' }'
def flag(k):return 'has_country_flag = '+w(k)
def on(k):return 'set_country_flag = '+w(k)
def off(k):return 'remove_country_flag = '+w(k)
def ex(n):return 'exists = event_target:'+n
def same(n):return 'is_same_value = event_target:'+n
def at(n,b):return 'event_target:'+n+' = { '+b+' }'
def clear(n):return cond(ex(n),'clear_global_event_target = '+n)
def keep(n):return 'save_global_event_target_as = '+n
def call(k):return w(k)+' = yes'
def tc(p):return 'dtp_tc_'+str(p)
def tp(p):return 'dtp_tp_'+str(p)
def row(p,j):return w('r'+str(p)+'_'+str(j))
def own(p):return w('own'+str(p))
def pin(p):return w('a'+str(p))
def clear_page(p):return '\n    '.join(clear(k)for k in [*[row(p,j)for j in rows],pin(p),own(p)])
def slot(k,key='dtp_pidx'):
    return choice([(cv(key,p),w(k)+' = { P = '+str(p)+' }')for p in seats])
def in_slot(p):return fr(cv('dtp_pidx',p))
def visible(p):return call('live'+str(p))
def view():return fr(join('has_country_flag = dtp_open',cv('dtp_tab',5)))
def can():return join('dtp_v_seat = yes',fr('is_ai = no dw5oryqj = yes'))
def bound(p):return join(ex(own(p)),fr(same(own(p))),ex(pin(p)),ex(tc(p)),at(tc(p),same(pin(p))))
def inlist(p,j):return join(visible(p),ex(row(p,j)),at(row(p,j),'is_colony = yes is_owned_by = event_target:'+tc(p)))
def valid(p,j):return call('ok'+str(p)+'_'+str(j))
def state():
    effects=[];triggers=[]
    def eff(k,b):effects.append(define(w(k),b))
    def trig(k,b):triggers.append(define(w(k),b))
    trig('manual',join(view(),fr(inv(flag('open')))))
    trig('panel',join(view(),fr(flag('open'))))
    trig('access',join(view(),fr(flag('open')),can()))
    trig('ready',join(call('access'),OR(*[AND(in_slot(p),ex(tc(p)))for p in seats])))
    for p in seats:
        trig('live'+str(p),join(call('access'),in_slot(p),fr(val('seat','dtp_pidx')),bound(p)))
        for j in rows:trig('ok'+str(p)+'_'+str(j),inlist(p,j))
    trig('live',join(call('panel'),OR(*[visible(p) for p in seats])))
    # Reclaim only a page whose recorded operator is this country. A disconnected
    # user's stale flag must never clear a new operator's page in the same slot.
    P='$P$'
    eff('clear',clear_page(P))
    eff('release',cond(join(ex(own(P)),same(own(P))),w('clear')+' = { P = $P$ }'))
    eff('leave',join(cond('is_variable_set = dtp_w_seat',slot('release',w('seat'))),off('open'),off('back'),off('busy'),off('more'),setv('seat',0)))
    # Page selection, counts and snapshots run in a single iteration. Colonies
    # on ships have no planet and cannot be passed to a planet effect.
    eff('start',join(w('clear')+' = { P = $P$ }',keep(own(P)),at(tc(P),keep(pin(P))+' save_event_target_as = dtp_w_src')))
    stash=choice([(fr(val('i',j)),'save_event_target_as = dtp_w_tmp'+str(j))for j in rows])
    take=join(fr(inc('i')),stash)
    add=join(fr(inc('n')),cond(fr(val('n',w('skip'),'>')),cond(fr(val('i',N,'<')),take)+' else_if = { limit = { from = { NOT = { '+flag('more')+' } } } '+fr(on('more'))+' }'))
    eff('record',add)
    valid_planet='is_colony = yes is_owned_by = event_target:dtp_w_src'
    # capital_scope is a colony. Only its planet can become the target.
    capgate='exists = capital_scope capital_scope = { exists = planet planet = { is_capital = yes '+valid_planet+' } }'
    capital=cond(capgate,'capital_scope = { planet = { save_event_target_as = dtp_w_cap dtp_w_record = yes } }')
    skip=inv(AND(ex(w('cap')),same(w('cap'))))
    loop='every_owned_colony = { limit = { exists = planet planet = { '+valid_planet+' '+skip+' } } planet = { dtp_w_record = yes } }'
    eff('walk',join(setv('n',0),setv('i',0),off('more'),at('dtp_w_src',join(capital,loop))))
    eff('publish','\n    '.join(cond(join(val('i',j,'>='),ex(w('tmp'+str(j)))),at(w('tmp'+str(j)),keep(row(P,j))))for j in rows))
    first=join(setv('skip',0),setv('page',1))
    # If the last page disappears, use a single bounded retry starting at page one.
    scan=join(setv('seat','dtp_pidx'),off('busy'),slot('start'),call('walk'),
              cond(join(val('skip',0,'>'),val('i',0)),join(first,call('walk'))),slot('publish'))
    eff('scan',cond(call('ready'),scan))
    eff('refresh',join(first,call('scan')))
    eff('begin',join(cond(flag('open'),call('leave')),on('open'),off('back'),off('busy'),first,call('scan')))
    # The dispatcher also opens dtp.1996 before synchronising editor scopes.
    back='remove_country_flag = dtp_open set_country_flag = dtp_pe_open country_event = { id = dtp.1996 scopes = { from = this } }'
    go=cond('NOT = { any_country = { has_country_flag = dtp_pe_open } }',back)+' else = { '+on('busy')+' }'
    eff('done',fr(cond(flag('back'),go)))
    return '\n'.join(effects),'\n'.join(triggers)

def locale():
    z={}
    def add(k,r,e,c):z[w(k)]=(r,e,c)
    add('list','Планеты A','Planets of A','A 的行星')
    add('list_tt','Показать колонии державы A. Столица идёт первой. Выберите строку, чтобы сменить цель редактора. Нужны права на планеты.',
        'List empire A’s colonies with the capital first. Select a row to change the editor target. Requires planet access.',
        '列出帝国 A 的殖民地，首都排在第一位。选择一行即可更改编辑目标。需要行星权限。')
    add('route_tt','Открыть список колоний A. Выбор планеты вернёт вас в этот раздел. Незавершённое подтверждение будет отменено.',
        'List A’s colonies. Picking a planet returns you to this section. Any pending confirmation is cancelled.',
        '查看 A 的殖民地。选定行星后返回本页，待确认的操作将取消。')
    add('guide','Другие способы','Other ways to select','其他选择方式')
    add('guide_tt','Как выбрать звезду, незаселённый мир или чужую планету через окно игры. Текущая цель сохранится.',
        'See how to target a star, uncolonised world or foreign planet from the game interface. Keeps your current target.',
        '查看如何通过游戏界面选择恒星、未殖民星球或其他帝国的行星。当前目标保持不变。')
    add('empire','Сменить A','Change A','更改 A')
    add('empire_tt','Перейти к выбору держав. Задайте A и снова откройте «Планеты». Уже выбранная планета останется целью до следующего выбора.',
        'Open empire selection. Set A, then open Planets again. The current planet stays selected until you choose another one.',
        '打开帝国选择界面。设置 A 后重新打开行星页。在选择新行星前，原目标保持不变。')
    add('second','Сменить B','Change B','更改 B')
    add('count','Миров  §Y[From.dtp_w_n]§!','Worlds  §Y[From.dtp_w_n]§!','共 §Y[From.dtp_w_n]§! 个星球')
    add('refresh','Обновить','Refresh','刷新')
    add('refresh_tt','Заново собрать список колоний A с первой страницы. Выбранная планета и её настройки не изменятся.',
        'Rebuild A’s list from page one. Keeps the selected planet and its settings.',
        '从第一页重新列出 A 的殖民地。已选行星及其设置保持不变。')
    add('prev','‹  Назад','‹  Previous','‹  上一页')
    add('prev_tt','Показать предыдущие восемь планет A. На первой странице кнопка недоступна.',
        'Show the previous eight planets of A. Unavailable on the first page.','显示 A 的前八个行星。第一页时不可用。')
    add('next','Далее  ›','Next  ›','下一页  ›')
    add('next_tt','Показать следующие восемь планет A. На последней странице кнопка недоступна.',
        'Show up to eight more planets of A. Unavailable on the last page.','显示 A 的后八个行星。最后一页时不可用。')
    add('page','Стр. §Y[From.dtp_w_page]§!    •    Нажмите на мир, чтобы выбрать его',
        'Page §Y[From.dtp_w_page]§!    •    Click a world to select it','第 §Y[From.dtp_w_page]§! 页    •    点击星球即可选中')
    add('returning','Стр. §Y[From.dtp_w_page]§!    •    Выберите мир для возврата в редактор',
        'Page §Y[From.dtp_w_page]§!    •    Pick a world to return to the editor','第 §Y[From.dtp_w_page]§! 页    •    选中星球后返回编辑器')
    add('busy','§HЦель выбрана. Другой игрок открыл редактор.§!',
        '§HTarget selected. Another player opened the editor.§!','§H已选中目标。另一位玩家已打开编辑器。§!')
    add('capital','§YСтолица§!','§YCapital§!','§Y首都§!')
    add('chosen','§GВыбрана§!','§GSelected§!','§G已选中§!')
    add('denied','§HСписок доступен ведущему и игрокам с правом «Планеты и системы».§!',
        '§HOnly the host and players with Planets and systems access can view the list.§!',
        '§H仅主持人和拥有行星与星系权限的玩家可查看列表。§!')
    add('none','§HНет державы A. Нажмите «Сменить A» и выберите державу.§!',
        '§HNo empire A. Use Change A to select an empire.§!','§H尚未指定帝国 A。请点击更改 A 选择帝国。§!')
    add('moved','§HДержава A изменилась. Нажмите «Обновить».§!',
        '§HEmpire A changed. Click Refresh.§!','§H帝国 A 已更改。请点击刷新。§!')
    add('empty','§gУ державы A нет колоний на планетах. Можно выбрать другой мир через окно игры.§!',
        '§gEmpire A has no planetary colonies. You can still select a world from its game window.§!',
        '§g帝国 A 没有行星殖民地。仍可通过游戏中的星球窗口选择目标。§!')
    add('lost','§HМир больше недоступен. Обновить список§!',
        '§HWorld no longer available. Refresh list§!','§H该星球已不可用。刷新列表§!')
    add('reset_tt','Мир исчез, потерял колонию или сменил владельца. Обновите список для A. Старая строка не меняет цель.',
        'This world disappeared, lost its colony or changed owner. Refresh A’s list. This row cannot change your target.',
        '该星球已消失、失去殖民地或更换所有者。请刷新 A 的列表。此行不会更改目标。')
    add('pick_tt','Выбрать эту планету для инструментов DTP. Владелец, A и B не изменятся. Повторный выбор безопасен. Ожидающее подтверждение будет отменено.',
        'Target this planet in DTP. The owner, A and B stay the same. Selecting it again is safe. Cancels pending confirmation.',
        '将此行星设为 DTP 目标。所有者、A 和 B 保持不变。可重复选择。待确认的操作将取消。')
    add('how','§gПланеты без колоний и звёзды можно выбирать через окно игры.§!',
        '§gUse the game window for uncolonised planets and stars.§!','§g未殖民的行星与恒星可通过游戏窗口选择。§!')
    for p in seats:
        a='§YA§!    ['+tc(p)+'.GetRealName]'
        add('name'+str(p),a,a,a)
        for j in rows:
            key=row(p,j)
            n='§Y['+key+'.GetName]§!'
            s='['+key+'.System.GetName]'
            c='['+key+'.GetClassName]'
            label=n+'     §g•§!     '+s+'     §g•   '+c+'§!'
            z[key]=(label,)*3
            # A second line in the tooltip keeps long names readable.
            z[key+'_tt']=tuple(n+r'\n'+x+s+'   •   '+c+r'\n$dtp_w_pick_tt$' for x in ('Система  ','System  ','星系  '))
    return z

def wording():
    return {
    'dqqkye0g':('Выбрать эту планету или звезду для раздела «Планеты». Цели A и B сохранятся.','Select this planet or star in Planets. Keeps A and B.','在行星页选中此行星或恒星。A 和 B 保持不变。'),
    'dqaoxax1':('Этот объект уже выбран в разделе «Планеты». Нажмите ещё раз, чтобы оставить его целью.','This object is selected in Planets. Click again to keep it targeted.','已在行星页选中此天体。再次点击可保持当前目标。'),
    'dq48dphd':('Выбрать звезду этой системы для раздела «Планеты». Класс звезды можно изменить в редакторе.','Select this system’s star in Planets. Its class can be changed in the editor.','在行星页选中该星系的恒星。可在编辑器中调整恒星类型。'),
    'dqg8uebe':('Планеты','Planets','行星'),
    'dqqc20gx':('ПЛАНЕТЫ','PLANETS','行星'),
    'dqy65l3g':('Открыт раздел планет. Выберите колонию A или откройте редактор текущей планеты.','Planets is open. Pick a colony of A or edit the current planet.','已打开行星页。请选择 A 的殖民地或编辑当前行星。'),
    'dqbt54m4':('Показать колонии державы A и редактор планет. Для выбора колонии окно планеты не требуется.','Show A’s colonies and the planet editor. Choose a colony without opening its planet window.','显示 A 的殖民地和行星编辑器。无需打开行星窗口即可选择殖民地。'),
    'dqct4ffq':('§gмир    •    система    •    тип планеты§!','§gworld    •    system    •    planet class§!','§g星球    •    星系    •    行星类型§!'),
    'dq43i77x':('§g«Планеты A» или окно планеты в игре§!','§gUse Planets of A or the planet window§!','§g通过 A 的行星页或游戏行星窗口选择§!'),
    'dq9imkbx':('§gВыберите мир через «Планеты A» слева§!','§gSelect a world via Planets of A on the left§!','§g点击左侧的 A 的行星来选择星球§!'),
    'dtp_b_missing_world':('§HУкажите мир в «Планетах»§!','§HChoose a world in Planets§!','§H请在行星页选择星球§!'),
    'dtp_o_world_tt':('Открыть редактор. Слева нажмите «Планеты A» для смены цели без открытия окна планеты в игре.','Open the editor. Use Planets of A on the left to change targets without opening a planet window.','打开编辑器。点击左侧 A 的行星即可切换目标，无需打开行星窗口。'),
    'dtp_need_tp':('Выберите мир в разделе «Планеты» или нажмите «Выбрать» в окне планеты или звезды.','Choose a world in Planets or use Select in a planet or star window.','在行星页选择星球，或在行星或恒星窗口点击选择。'),
    'dqnk8fcv':('Открыть редактор планеты и системы','Open planet and system editor','打开行星与星系编辑器'),
    'dq2y6nt7':('Редактировать текущую планету и её систему. Чтобы сменить цель, нажмите на строку в «Планетах A» или выберите объект в окне игры.','Edit the selected planet and its system. To change targets, click a row in Planets of A or select an object in its game window.','编辑所选行星与星系。点击 A 的行星中的一行或通过游戏窗口选择其他目标。'),
    'dqg3pl9d':('§YДругие миры§!   Откройте планету или звезду и нажмите «Выбрать» на панели DTP.','§YOther worlds§!   Open a planet or star and click Select on the DTP strip.','§Y其他星球§!   打开行星或恒星窗口，在 DTP 面板点击选择。'),
    'dqdp1nzs':('§YВ редакторе§!   Класс, размер, колония, звезда, залежи, районы, зоны и здания','§YEditor§!   Class, size, colony, star, deposits, districts, zones and buildings','§Y编辑器§!   行星类型、规模、殖民地、恒星、矿藏、区划、分区与建筑'),
    'dq64awg3':('Перенести центр списка к выбранной планете P. Сменить P можно в разделе «Планеты».','Centre the list on planet P. Change P in Planets.','将列表中心移至所选行星 P。可在行星页更换 P。'),
    'dq40l7cu':('§YУГРОЗЫ И ФЛОТЫ§!  §gпоявятся у выбранной планеты§!','§YTHREATS AND FLEETS§!  §gspawn at the chosen planet§!','§Y威胁与舰队§!  §g在所选行星附近生成§!'),
    }

def button(k,gate,effect='',allow='always = yes'):
    return k+' = {\n    potential = { '+gate+' }\n    allow = { '+allow+' }\n    effect = { '+('hidden_effect = { '+effect+' } ' if effect else '')+'}\n}\n'

def panel(small):
    defs=[];gui=[]
    Y,H,A,R,dy,rh,F,Q=(207,28,241,275,32,28,537,582) if small else (232,32,272,312,38,34,620,669)
    X=-668
    def add(key,test,do='',allow='always = yes'):
        defs.append(button(w(key),test,do,allow))
    def put(key,x,y,width,h,style,bt='',tt='',fx='',passive=False,left=False):
        line=element(w(key),x,y,width,h,style,w(bt) if bt else '',w(tt) if tt else '',fx,passive)
        if left:line=line.replace(' alwaysTransparent=yes}', ' format=left alwaysTransparent=yes}')
        gui.append(line)
    def hint(k,test,y,text):
        add(k,test)
        put(k,X,y,866,H,'band',text,passive=True)
    manual=call('manual');panel=call('panel');access=call('access');ready=call('ready');live=call('live')
    add('manual',manual)
    add('panel',panel)
    add('live',live)
    for k,label,gate,action,x,l in [('open','list',manual,'begin',X,181),('other','guide',panel,'leave',X+187,192)]:
        add(k,gate,cond(gate,fr(call(action))))
        put(k,x,Y,l,H,'btn',label,label+'_tt')
        put(k+'_on',x,Y,l,H,'btn_on',label,fx=w('panel' if k=='open' else 'manual'),passive=True)
    # Use exactly the existing empire picker route. It selects neither a random
    # empire nor the operator if the original A disappears.
    route=fr(join(sv('dtp_act',3),'dyth6y12 = yes country_event = { id = dtp.29999 }'))
    add('empire',access,cond(access,route))
    put('empire',-112,A,149,H,'btn_go','empire','empire_tt')
    add('refresh',access,cond(ready,fr(call('refresh'))),'custom_tooltip = { fail_text = dtp_w_none '+ready+' }')
    put('refresh',43,A,155,H,'btn','refresh','refresh_tt')
    for p in seats:
        key='name'+str(p)
        add(key,join(access,in_slot(p),ex(tc(p))))
        put(key,X,A,428,H,'band',key,passive=True)
    put('count',-234,A,116,H,'field','count',fx=w('live'),passive=True)
    hint('denied',join(panel,inv(AND(can()))),R,'denied')
    hint('none',join(access,inv(ready)),R,'none')
    hint('moved',join(ready,inv(live)),R,'moved')
    hint('empty',join(live,fr(val('n',0))),R,'empty')
    # One row-wide hit area. Native planet icon matches the planet nav and has
    # no hitbox. The text is clipped to its own central lane, leaving two badges.
    for j in rows:
        y=R+(j-1)*dy
        for p in seats:
            key=row(p,j)
            gate=valid(p,j)
            pick=join('dtp_disarm = yes',at(key,'dtp_set_tp = yes'),call('done'),fr('dtp_vsync = yes'))
            defs.append(button(key,gate,cond(gate,pick)))
            put(key[6:],X,y,866,rh,'btn',tt=key[6:]+'_tt')
            put(key[6:]+'_label',-528,y,613,rh,'label',key[6:],fx=key,passive=True,left=True)
        suf=str(j)
        occupied=join(live,fr(val('i',j,'>=')))
        line=OR(*[valid(p,j)for p in seats])
        add('row'+suf,join(occupied,line))
        gui.append('effectbuttonType={name="dtp_w_ico'+suf+'" position={x=-656 y='+str(y+(rh-20)//2)+'} size={x=20 y=20} quadTextureSprite="GFX_planet_type_continental" scale=0.55 effect="dtp_w_row'+suf+'" alwaysTransparent=yes}')
        for k,x,width in [('chosen',-630,96),('capital',90,104)]:
            condition=OR(*[AND(valid(p,j),ex(tp(p)),at(row(p,j),same(tp(p))))for p in seats]) if k=='chosen' else OR(*[AND(valid(p,j),at(row(p,j),'is_capital = yes'))for p in seats])
            add(k+suf,join(occupied,condition))
            put(k+suf,x,y,width,rh,'label',k,fx=w(k+suf),passive=True)
        put('mark'+suf,X+2,y+3,4,rh-6,'accent',fx=w('chosen'+suf),passive=True)
        lost=join(occupied,inv(line))
        add('lost'+suf,lost,cond(join(lost,ready),fr(call('refresh'))))
        put('lost'+suf,X,y,866,rh,'btn_warn','lost','reset_tt')
    for key,sign,check,x in [('prev',-1,val('skip',N,'>='),X),('next',1,flag('more'),34)]:
        step=join(inc('skip',sign*N),inc('page',sign),call('scan'))
        allowed=fr(check)
        add(key,live,cond(join(live,allowed),fr(step)),allowed)
        put(key,x,F,164,H,'btn',key,key+'_tt')
    for k,c in [('page',inv(flag('back'))),('returning',join(flag('back'),inv(flag('busy')))),('busy',flag('busy'))]:
        add(k,join(live,fr(c)))
        put(k,-498,F,526,H,'label',k,passive=True)
    put('how',X,F,866,H,'label','how',fx=w('manual'),passive=True)
    return '\n'.join(defs),'\n'.join(gui),Q

manual_labels='dq5mopa3 dqbsdp1f dq67jfln dqrxa6b8 dqozv7v0 dqsgavxw dqdp1nzs dqq43cov dqg3pl9d dql4irw9'.split()
quick='dqituyx5 dqqzkgwh dq4rmtcu dq1s0eck'.split()
def main_gui(g,small):
    b,layout,Q=panel(small)
    results=[];checked=[]
    for line in g.splitlines():
        p=re.search(r'name="(\w+)"',line)
        n=p[1] if p else ''
        if n in manual_labels:
            line=sub1(line,'effect="dqz75occ"','effect="dtp_w_manual"')
            checked.append(n)
        if n in quick:
            line=re.sub(r'(position=\{x=-?\d+ y=)\d+',lambda a:a[1]+str(Q),line)
            checked.append(n)
        if n=='dqabo3go':
            line=sub1(line,'buttonText="dq5seu51"','buttonText="dtp_w_second"')
        if n=='dqnk8fcv':
            line=sub1(sub1(line,'position={x=-668 ','position={x=-283 '),'size={x=866 ','size={x=481 ')
            checked.append(n)
        results.append(line)
        if n=='dq1s0eck':results.append(layout)
    assert sorted(checked)==sorted(manual_labels+quick+['dqnk8fcv']),checked
    return '\n'.join(results)+('\n' if g.endswith('\n') else ''),b

def editor_gui(g,small):
    # The switch is a real event option. Close and all fourteen original
    # destinations remain visible, including in the 700-unit compact window.
    step=32 if small else 40
    y0=104 if small else 126
    block0=re.search(r'(?ms)^containerWindowType = \{\n\s*name = "dtp_peopt_close".*?^\t\}',g)[0]
    extra=block0.replace('dtp_peopt_close','dtp_peopt_worlds').replace('GFX_dtp_btn_danger','GFX_dtp_btn_go')
    g=sub1(g,block0,extra+'\n'+block0)
    old=495 if small else 604
    a='size = { x = 194 y = '+str(old)+' }'
    height=step*16+4
    assert g.count(a)==14
    g=g.replace(a,'size = { x = 194 y = '+str(height)+' }')
    # Keep both legend rows. Names can differ by section.
    def shift(a):
        y=int(a[2])
        return a[1]+str(y0+height+6+(y-(609 if small else 740)))
    g,n=re.subn(r'(position=\{x=18 y=)('+(r'609|629|630'if small else r'740|764')+r')(?=\} size=\{x=190 )',shift,g)
    assert n==28,n
    return g

def editor_events(s):
    anchor='\toption = {\n\t\tname = dtp_peopt_close\n'
    assert s.count(anchor)==14
    new='''\toption = {
\t\tname = dtp_peopt_worlds
\t\tcustom_gui = "dtp_peopt_worlds"
\t\tcustom_tooltip = dtp_w_route_tt
\t\ttrigger = { is_ai = no dw5oryqj = yes dtp_v_seat = yes }
\t\thidden_effect = {
\t\t\tdtp_disarm = yes
\t\t\tremove_country_flag = dtp_pe_open
\t\t\tif = {
\t\t\t\tlimit = { is_ai = no dw5oryqj = yes dtp_v_seat = yes is_variable_set = dtp_petab }
\t\t\t\tset_country_flag = dtp_open
\t\t\t\tset_variable = { which = dtp_tab value = 5 }
\t\t\t\tdtp_w_begin = yes
\t\t\t\tset_country_flag = dtp_w_back
\t\t\t}
\t\t\tdtp_vsync = yes
\t\t}
\t}
'''
    return s.replace(anchor,new+anchor)

def upgrade(mods):
    m=mods[0]
    assert 'version="'+OLD+'"' in rd(m/'descriptor.mod')
    f=m/'events/dtp_dispatch_01.txt'
    starter='hidden_effect = { from = { set_variable = { which = dtp_tab value = 5 } } }'
    route=sub1(rd(f),starter,starter[:-4]+' dtp_w_begin = yes } }')
    first='id = dtp.30000'
    a=route.index(first)
    b=route.index('dtp_load = yes',a)
    # Enter the list with the displayed A. A disappeared between clicks?
    # Show the explicit missing-empire state instead of selecting the operator.
    head=sub1(route[a:b],'dxgtkrc = yes','if = { limit = { NOT = { check_variable = { which = dtp_act value = 7 } } } dxgtkrc = yes }')
    save(f,route[:a]+head+route[b:])
    f=m/'events/dtp_events.txt'
    save(f,editor_events(rd(f)))
    f=m/'common/scripted_effects/dtp_scripted_effects_03.txt'
    header='dtp_vsync = {\n\toptimize_memory'
    leave=cond(join(flag('open'),OR(inv('has_country_flag = dtp_open'),inv(cv('dtp_tab',5)))),call('leave'))
    save(f,sub1(rd(f),header,header+'\n    '+leave))
    f=m/'common/scripted_effects/dtp_scripted_effects.txt'
    header='dtp_v_new_seat = {\n    optimize_memory'
    # Inline this once so older test harnesses exercising reallocation still see the full cleanup.
    save(f,sub1(rd(f),header,header+'\n    '+clear_page('$N$')+'\n    '+join(off('open'),off('back'),off('busy'),off('more'))))
    old=wording()
    for folder in (m/'localisation').iterdir():
        j=langidx(folder)
        todo=set(old)
        for f in folder.glob('*.yml'):
            def change(a):
                k=a[1]
                todo.remove(k)
                return ' '+k+':0 "'+old[k][j]+'"'
            raw=rd(f)
            data=re.sub(r'(?m)^ ('+'|'.join(old)+r'):0 ".*"$',change,raw.replace('§g'+OLD+'§!','§g'+V+'§!'))
            if raw!=data:save(f,data)
        assert not todo,(folder,todo)
    labels=locale()
    labels['dtp_peopt_worlds']=labels['dtp_w_list']
    write_strings(m,'dtp_worlds',labels)
    small='name="dqsy9yxc" position={x=-890 y=56} size={x=1100 y=619}' in rd(m/'interface/dtp_planet_editor.gui')
    b=None
    for mod in mods:
        f=mod/'interface/dtp_planet_editor.gui'
        if f.is_file():
            g,buttons=main_gui(rd(f),small)
            assert b in (None,buttons)
            b=buttons;save(f,g)
        f=mod/'interface/dtp_planet_windows.gui'
        if f.is_file():save(f,editor_gui(rd(f),small))
        for f in (mod/'descriptor.mod',mod.parent/(mod.name+'.mod'),mod/'README.txt'):
            if f.is_file():save(f,rd(f).replace(OLD,V))
    a,t=state()
    for d,content in [('scripted_effects',a),('scripted_triggers',t),('button_effects',b)]:
        path=m/'common'/d/'dtp_worlds.txt'
        assert not path.exists()
        assert content.count('{')==content.count('}')
        save(path,'# DTP 12.8.5 | generated by tools/planets85.py\n'+content)
    f=m/'tools/test_native_icons.py'
    if f.is_file():save(f,rd(f).replace("'"+OLD+"'","'"+V+"'"))
    f=m/'tools/gen3.py'
    if f.is_file() and '"planets85.py"' not in rd(f):
        save(f,sub1(rd(f),'"active83.py", "memory84.py"','"active83.py", "memory84.py", "planets85.py"').replace('# DTP 12.8.4. On a clean target','# DTP 12.8.5. On a clean target'))
    from share85 import upgrade as share_buttons
    stats=share_buttons(m)
    print(json.dumps(dict(shared=stats,compact=small,rows=N,seats=len(seats),new_labels=len(labels),updated_labels=len(old),colonies=a.count('every_owned_colony = {'))))
if __name__=='__main__':upgrade([Path(k)for k in sys.argv[1:]])

