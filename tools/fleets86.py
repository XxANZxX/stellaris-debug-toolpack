#!/usr/bin/env python3
"""DTP 12.8.6. Apply after planets85 to fresh output. No polling and no new assets.
Separate fleet snapshots from planet rows: never promote a fleet as a planet in a
localisation key. The only persisted choice is the existing dtp_tf_<seat>.
"""
from pathlib import Path
import re,sys,json
from review42 import rd,save,sub1,block,cv,sv,element,langidx,write_strings
from gifts70 import fr,cond,choice,OR,AND,inv,define
from planets85 import join,at,same,clear,ex,keep,in_slot,button,tc,seats,rows,N
OLD='12.8.5'
V='12.8.6'
def n(k):return 'dtp_nv_'+k
def val(k,v,op='='):return cv(n(k),v,op)
def setv(k,v):return sv(n(k),v)
def inc(k,v=1):return 'change_variable = { which = '+n(k)+' value = '+str(v)+' }'
def flag(k):return 'has_country_flag = '+n(k)
def on(k):return 'set_country_flag = '+n(k)
def off(k):return 'remove_country_flag = '+n(k)
def call(k):return n(k)+' = yes'
def tf(p):return 'dtp_tf_'+str(p)
def row(p,j):return n('r'+str(p)+'_'+str(j))
def own(p):return n('own'+str(p))
def pin(p):return n('a'+str(p))
def hold(k,p):return n(k+str(p))
def clear_page(p):return '\n    '.join(clear(k)for k in [*[row(p,j)for j in rows],pin(p),own(p)])
def slot(k,key='dtp_pidx'):
    return choice([(cv(key,p),n(k)+' = { P = '+str(p)+' }')for p in seats])
def visible(p):return call('live'+str(p))
def valid(p,j):return call('ok'+str(p)+'_'+str(j))
def view():return fr(join('has_country_flag = dtp_open',cv('dtp_tab',6)))
def can():return join('dtp_v_seat = yes',fr('is_ai = no dwukni4p = yes'))
def bound(p):return join(ex(own(p)),fr(same(own(p))),ex(pin(p)),ex(tc(p)),at(tc(p),same(pin(p))))
def cmd(k):return cv('dtp_act',k)
def back():return fr(flag('back'))
def ops():return call('ops')
def arm(k):return 'has_country_flag = dtp_arm_'+k
def pending():return OR(arm('fl_tr'),arm('fl_del'),arm('mass_fl'))
def clear_locks(p):return '\n    '.join(clear(hold(k,p)) for k in ('actor','src','dst','owner'))
def protected():
    return OR(*['has_fleet_flag = dtp_'+k for k in ('marker','beacon','pick_tool')])
def member():
    return join('is_scope_type = fleet is_mobile = yes num_ships > 0',inv(protected()))
def matches(p):
    subject='dtp_'+p
    return join(ex(subject),ex(hold('src','$P$')),at(subject,same(hold('src','$P$'))))
def state():
    effects=[];triggers=[]
    def eff(k,b):effects.append(define(n(k),b))
    def trig(k,b):triggers.append(define(n(k),b))
    P='$P$'
    trig('panel',join(view(),fr(flag('open'))))
    trig('ops',join(view(),fr(inv(flag('open')))))
    trig('access',join(view(),fr(flag('open')),can()))
    trig('ready',join(call('access'),OR(*[AND(in_slot(p),ex(tc(p)))for p in seats])))
    for p in seats:
        trig('live'+str(p),join(call('access'),in_slot(p),fr(val('seat','dtp_pidx')),bound(p)))
        for j in rows:
            trig('ok'+str(p)+'_'+str(j),join(visible(p),ex(row(p,j)),at(row(p,j),join('is_owned_by = event_target:'+tc(p),call('eligible')))))
    trig('live',join(call('panel'),OR(*[visible(p) for p in seats])))
    # Military uses the exact same definition as the existing military handover.
    # "All" also includes mobile non-civilian fleets with no military ship.
    trig('eligible',join(member(),OR(fr(val('kind',0)),AND(fr(val('kind',1)),'dxiwryh = yes'),AND(fr(val('kind',2)),'is_civilian = yes'))))
    eff('clear',clear_page(P))
    eff('release',cond(join(ex(own(P)),same(own(P))),n('clear')+' = { P = $P$ }'))
    discard=' '.join(cond('is_variable_set = '+n('ships'+str(j)),'clear_variable = '+n('ships'+str(j))) for j in rows)
    eff('leave',join(cond('is_variable_set = dtp_nv_seat',slot('release',n('seat'))),off('open'),off('back'),off('busy'),off('more'),discard,setv('seat',0)))
    eff('start',join(n('clear')+' = { P = $P$ }',keep(own(P)),at(tc(P),keep(pin(P))+' save_event_target_as = dtp_nv_country')))
    # num_ships is exported only for the eight visible rows. Copy it to the
    # operator in the same click and clear the single temporary fleet variable.
    stash=choice([(fr(val('i',j)),join('save_event_target_as = dtp_nv_tmp'+str(j),fr(setv('ships'+str(j),'prev.dtp_nv_qty')))) for j in rows])
    take=join(fr(inc('i')),'export_trigger_value_to_variable = { trigger = num_ships variable = dtp_nv_qty }',stash,'clear_variable = dtp_nv_qty')
    add=join(fr(inc('n')),cond(fr(val('n',n('skip'),'>')),cond(fr(val('i',N,'<')),take)+' else_if = { limit = { '+fr(inv(flag('more')))+' } '+fr(on('more'))+' }'))
    loop='every_owned_fleet = { limit = { is_owned_by = event_target:dtp_nv_country dtp_nv_eligible = yes } '+add+' }'
    eff('walk',join(setv('n',0),setv('i',0),off('more'),at('dtp_nv_country',loop)))
    eff('publish','\n    '.join(cond(join(val('i',j,'>='),ex(n('tmp'+str(j)))),at(n('tmp'+str(j)),keep(row(P,j)))) for j in rows))
    first=join(setv('skip',0),setv('page',1))
    scan=join(setv('seat','dtp_pidx'),off('busy'),slot('start'),call('walk'),
              cond(join(val('skip',0,'>'),val('i',0)),join(first,call('walk'))),slot('publish'))
    eff('scan',cond(call('ready'),scan))
    eff('refresh',join(first,call('scan')))
    eff('begin',join(cond(flag('open'),call('leave')),on('open'),off('back'),off('busy'),setv('kind',0),first,call('scan')))
    resume=join('remove_country_flag = dtp_open set_country_flag = dtp_ed_open',
                'country_event = { id = dtp.1995 scopes = { from = this } }')
    eff('return',cond('NOT = { any_country = { has_country_flag = dtp_ed_open } }',resume)+' else = { '+on('busy')+' }')
    # The arm flags on existing actions are disarmed at the top of dtp.30002.
    # Check actor, targets, owner, mode and permission before those flags clear.
    eff('unlock',cond(join(ex(hold('actor',P)),same(hold('actor',P))),clear_locks(P)))

    k_actor,k_src,k_dst,k_owner=[hold(k,P) for k in ('actor','src','dst','owner')]
    focus=at('dtp_f',join(keep(k_src),cond('exists = owner','owner = { '+keep(k_owner)+' } '+fr(on('owned')))))
    eff('lock',join(clear_locks(P),keep(k_actor),off('owned'),
            cond(cmd(267),at('dtp_t',keep(k_src)))+' else = { '+focus+' }',
            cond(inv(cmd(262)),at('dtp_r',keep(k_dst))),on('pending'),setv('lockslot','dtp_pidx')))
    eff('snapshot',slot('lock'))
    source=OR(AND(cmd(271),matches('t')),AND(inv(cmd(271)),matches('f'),at('dtp_f',OR(
        AND(fr(flag('owned')),'exists = owner',ex(k_owner),'owner = { '+same(k_owner)+' }'),
        AND(fr(inv(flag('owned'))),inv('exists = owner'))))))
    recipient=OR(cmd(270),AND(ex('dtp_r'),ex(k_dst),at('dtp_r',same(k_dst))))
    trig('same',join(ex(k_actor),same(k_actor),source,recipient))
    trig('confirm',join(view(),can(),flag('pending'),val('lockslot','dtp_pidx'),
        OR(AND(cmd(269),arm('fl_tr')),AND(cmd(270),arm('fl_del')),AND(cmd(271),arm('mass_fl'),ops())),
        OR(*[AND(cv('dtp_pidx',p),n('same')+' = { P = '+str(p)+' }') for p in seats])))
    return '\n'.join(effects),'\n'.join(triggers)

def locale():
    z={}
    def add(k,r,e,c):z[n(k)]=(r,e,c)
    add('list','Флоты A','Fleets of A','A 的舰队')
    add('list_tt','Показать подвижные флоты державы A. Выбор строки задаёт флот F. Метки и служебные корабли DTP скрыты.',
        'List empire A’s mobile fleets. Select a row to target fleet F. DTP markers and utility ships are hidden.',
        '列出帝国 A 的可移动舰队。选择一行即可指定舰队 F。DTP 标记和工具舰船已隐藏。')
    add('editor_tt','Выбрать флот F из флотов A и вернуться в тот же раздел конструктора. Неподтверждённое действие будет отменено.',
        'Pick F from A’s fleets and return to this builder section. Cancels any pending confirmation.',
        '从 A 的舰队中选择 F 并返回当前建造页。待确认的操作将取消。')
    add('return','Вернуться в конструктор','Return to builder','返回建造器')
    add('return_tt','Вернуться в «Флот и армии» с прежним флотом F. Сохранится открытая категория.',
        'Return to Fleet and armies with the current F and the same category.',
        '保留当前目标 F 并返回舰队与陆军的原分类。')
    add('other','Для державы A','Empire A actions','帝国 A 操作')
    add('other_tt','Создать флот для A, отремонтировать все её флоты или передать её военные флоты B. Фильтр списка на эти команды не влияет.',
        'Create a fleet for A, repair all of A’s fleets or transfer A’s military fleets to B. The list filter does not restrict those actions.',
        '为 A 创建舰队、修复 A 的所有舰队或将其军事舰队转交给 B。列表筛选条件不会限制这些操作。')
    add('count','Флотов  §Y[From.dtp_nv_n]§!','Fleets  §Y[From.dtp_nv_n]§!','舰队  §Y[From.dtp_nv_n]§!')
    add('empire','Сменить A','Change A','更改 A')
    add('empire_tt','Укажите A и заново откройте «Флот». Флот F останется прежним до выбора другой строки.',
        'Set A and reopen Fleet. F stays selected until you choose another fleet.',
        '设置 A 后重新打开舰队页。选择其他舰队前，目标 F 保持不变。')
    add('refresh','Обновить','Refresh','刷新')
    add('refresh_tt','Заново посчитать флоты A и корабли с первой страницы. Фильтр сохранится. Обновите список после объединения или разделения флотов.',
        'Recount fleets of A and their ships from page one, keeping the filter. Refresh after fleets merge or split.',
        '重新统计 A 的舰队和舰船，从第一页显示并保留筛选条件。合并或拆分舰队后请刷新。')
    add('f0','Все','All','全部')
    add('f1','Военные','Military','军事')
    add('f2','Гражданские','Civilian','民用')
    add('f0_tt','Показать подвижные флоты A с кораблями, включая транспортные. Станции и служебные метки DTP не входят в выбор.',
        'Show mobile fleets with ships, including transports. Stations and DTP markers are excluded.',
        '显示有舰船的可移动舰队，包括运输舰队。不包括空间站和 DTP 标记。')
    add('f1_tt','Показать подвижные флоты A хотя бы с одним кораблём военного класса. Влияет только на список.',
        'List mobile fleets of A containing a military-class ship. Only filters this list.',
        '仅显示 A 至少包含一艘军事类舰船的可移动舰队。仅筛选本列表。')
    add('f2_tt','Показать подвижные флоты, которые игра считает гражданскими. Остальные доступны в фильтре «Все».',
        'List mobile fleets classified as civilian by the game. Use All for other fleets.',
        '显示被游戏判定为民用的可移动舰队。其他舰队可在全部中查看。')
    add('sys','§gСистема§!','§gSystem§!','§g星系§!')
    add('ships','§gКорабли§!','§gShips§!','§g舰船§!')
    add('status','§gСтатус§!','§gStatus§!','§g状态§!')
    add('prev','‹  Назад','‹  Previous','‹  上一页')
    add('prev_tt','Показать предыдущие восемь флотов. На первой странице кнопка недоступна.',
        'Show the previous eight fleets. Unavailable on page one.','显示前八支舰队。第一页时不可用。')
    add('next','Далее  ›','Next  ›','下一页  ›')
    add('next_tt','Показать следующие восемь флотов. На последней странице кнопка недоступна.',
        'Show the next eight fleets. Unavailable on the last page.','显示后八支舰队。最后一页时不可用。')
    add('page','Стр. §Y[From.dtp_nv_page]§!    •    Внизу команды для выбранного флота F',
        'Page §Y[From.dtp_nv_page]§!    •    Actions below target fleet F','第 §Y[From.dtp_nv_page]§! 页    •    下方操作作用于已选舰队 F')
    add('returning','Стр. §Y[From.dtp_nv_page]§!    •    Выберите флот для возврата в конструктор',
        'Page §Y[From.dtp_nv_page]§!    •    Pick a fleet to return to the builder','第 §Y[From.dtp_nv_page]§! 页    •    选择舰队后返回建造器')
    add('busy','§HКонструктор занят. Цель сохранена.§!','§HBuilder in use. Your target is saved.§!','§H建造器正被占用。目标已保留。§!')
    add('selected','§GВыбран§!','§GSelected§!','§G已选中§!')
    add('combat','§HВ бою§!','§HIn combat§!','§H战斗中§!')
    add('outside','§gВне системы§!','§gOutside a system§!','§g星系外§!')
    add('empty','§gПодходящих флотов нет. Проверьте державу A и фильтр или выберите флот в игре.§!',
        '§gNo matching fleets. Check A and the filter, or pick a fleet in the game.§!',
        '§g没有符合条件的舰队。请检查 A 和筛选条件，或在游戏中选择舰队。§!')
    add('missing','§HДержава A не выбрана. Нажмите «Сменить A».§!',
        '§HNo empire A. Click Change A.§!','§H尚未指定帝国 A。请点击更改 A。§!')
    add('moved','§HДержава A изменилась. Нажмите «Обновить».§!',
        '§HEmpire A changed. Click Refresh.§!','§H帝国 A 已更改。请点击刷新。§!')
    add('lost','§HФлот недоступен. Обновить список§!','§HFleet unavailable. Refresh list§!','§H舰队已不可用。刷新列表§!')
    add('lost_tt','Флот исчез, сменил владельца или вышел из фильтра. Нажатие только обновляет список.',
        'The fleet vanished, changed owner or no longer matches. Clicking only refreshes the list.',
        '舰队已消失、更换所有者或不再符合筛选条件。点击只会刷新列表。')
    add('seat','§HДля списка требуется свободное место организатора DTP.§!',
        '§HThe list requires an available DTP operator slot.§!','§H需要可用的 DTP 管理员席位。§!')
    add('pick_tt','Выбрать флот F без открытия окна в игре. Владелец и цели A и B сохранятся. Ожидающее подтверждение отменится. Число кораблей указано на момент обновления.',
        'Select F without opening the game’s fleet window. Keeps the owner, A and B. Cancels pending confirmation. Ship counts reflect the latest refresh.',
        '无需打开游戏的舰队窗口即可选择 F。所有者、A 和 B 保持不变。取消待确认操作。舰船数以上次刷新时为准。')
    add('batch','§YДЕРЖАВА A§!    •    Создание флота и команды для всей державы',
        '§YEMPIRE A§!    •    Create a fleet or act on all of A’s fleets','§Y帝国 A§!    •    创建舰队或对 A 的舰队执行批量操作')
    add('cap_hint','§gПроцент задаёт долю лимита флотилии державы A для нового флота.§!',
        '§gThe percentage sets the share of A’s naval capacity used for a new fleet.§!',
        '§g百分比决定创建新舰队时所用的 A 海军容量比例。§!')
    add('batch_hint','§HФильтр списка не ограничивает массовые действия.§! Перед передачей проверьте A и B.',
        '§HList filters do not restrict bulk actions.§! Check A and B before a transfer.',
        '§H列表筛选条件不影响批量操作。§! 转交之前请确认 A 和 B。')
    add('target_hint','§YФлот F§! выбран отдельно. Четыре кнопки внизу действуют на него.',
        '§YFleet F§! is selected separately. The four buttons below apply to F.',
        '§Y舰队 F§! 单独选择。下方四个按钮作用于 F。')
    add('manual_hint','Можно выбрать F через «Флоты A» или в окне любого флота кнопкой «Выбрать флот».',
        'Pick F via Fleets of A, or use Select fleet in any fleet window.',
        '可通过 A 的舰队选择 F，也可在任意舰队窗口中点击选择舰队。')
    for j in rows:
        number='§Y[From.dtp_nv_ships'+str(j)+']§!'
        add('qty'+str(j),number+'  кор.',number+'  ships',number+'  艘')
    for p in seats:
        a='§YA§!    ['+tc(p)+'.GetRealName]'
        add('name'+str(p),a,a,a)
        for tag in ('own','free'):
            z[n('head'+str(p)+tag)]=('§YF§!    $dtp_b_fleet'+str(p)+'_'+tag+'$',)*3
        for j in rows:
            key=row(p,j)
            fleet='§Y['+key+'.GetName]§!'
            system='['+key+'.System.GetName]'
            z[key]=(fleet,)*3
            z[key+'_sys']=(system,)*3
            z[key+'_tt']=(fleet+r'    •    ['+key+r'.Owner.GetRealName]\n$dtp_nv_pick_tt$',)*3
    z['dtp_edopt_fleets']=z['dtp_nv_list']
    return z

def wording():
    return {
     'dqkw9575':('Раздел «Флот» открыт. Выберите строку в «Флотах A» или используйте окно флота в игре.','Fleet is open. Choose a row in Fleets of A or use the in-game fleet window.','已打开舰队页。请在 A 的舰队中选择一行或使用游戏内舰队窗口。'),
     'dqfln33m':('Показать флоты A. Выберите флот F для ремонта, переноса или передачи. Создание флотов находится на вкладке «Для державы A».','Open A’s fleets and choose F to repair, move or transfer it. For creation use Empire A actions.','显示 A 的舰队。选择舰队 F 进行维修、移动或转交。创建舰队请使用帝国 A 操作。'),
     'dqf85d3w':('§gвыбор флота F и управление§!','§gselect and manage fleet F§!','§g选择和管理舰队 F§!'),
     'dqhwlpix':('§g«Флоты A» или окно флота в игре§!','§gUse Fleets of A or the fleet window§!','§g通过 A 的舰队或游戏舰队窗口选择§!'),
     'dtp_b_missing_fleet':('§HУкажите F в разделе «Флот»§!','§HPick F in Fleet§!','§H请在舰队页选择 F§!'),
     'dtp_need_tf':('Выберите строку на вкладке «Флоты A» или нажмите «Выбрать флот» в окне флота.','Choose a row in Fleets of A or click Select fleet in a fleet window.','请在 A 的舰队中选择一行或在舰队窗口点击选择舰队。'),
     'dtp_v_guide_ed14':('«Флоты A» слева меняет F. Проверьте, кому принадлежит выбранный флот.','Use Fleets of A on the left to change F. Check its owner.','在左侧点击 A 的舰队即可更换 F。请核对所选舰队的所有者。'),
     'dq17i5ux':('§g«Флоты A» слева открывает список. Можно также нажать «Выбрать флот» в окне флота.§!','§gUse Fleets of A on the left, or click Select fleet in a fleet window.§!','§g通过左侧的 A 的舰队选择舰队，或在舰队窗口中点击选择舰队。§!'),
     'dq3g9hw1':('Ремонт F','Repair F','修复 F'),
     'dqlk7r5r':('Перенести F к P','Move F to P','将 F 移至 P'),
     'dq7ufzks':('Передать F в B','Give F to B','将 F 转交给 B'),
     'dq08ijx8':('Удалить F','Delete F','删除 F'),
     'dq9lbdxl':('Полностью отремонтировать выбранный флот F. Его владелец виден вверху.','Fully repair selected fleet F. Its owner is shown above.','完全修复所选舰队 F。上方显示其所有者。'),
     'dq7zo4a5':('Мгновенно перенести выбранный флот F к планете P. Сначала выберите P в «Планетах». Автоматической отмены нет.','Immediately move selected fleet F to planet P. Choose P in Planets first. No automatic undo.','将所选舰队 F 立即移至行星 P。请先在行星页选择 P。操作无法自动撤销。'),
     'dq6bl6fq':('Передать выбранный флот F державе B после подтверждения. Смена цели или владельца отменит запрос.','Transfer selected fleet F to B after confirmation. A changed target or owner invalidates the request.','确认后将所选舰队 F 转交给 B。目标或所有者变更后请求失效。'),
     'dqtziwvc':('Удалить выбранный флот F без обломков после подтверждения. Действие необратимо.','Delete selected fleet F without debris after confirmation. Cannot be undone.','确认后删除所选舰队 F，不会留下残骸。无法撤销。'),
     'dqqzld7b':('Отремонтировать все флоты A независимо от фильтра и выбранного F.','Repair every fleet of A regardless of the list filter or selected F.','修复 A 的所有舰队，不受列表筛选和已选 F 的影响。'),
     'dq6jbehu':('После подтверждения передать B все военные флоты A на момент выполнения. Фильтр списка и F не ограничивают эту команду.','On confirmation transfer all current military fleets of A to B. The filter and F do not restrict this action.','确认后将 A 当前所有军事舰队转交给 B。此操作不受筛选条件和 F 的限制。'),
    }

single=['dq3g9hw1','dqlk7r5r','dq7ufzks','dq08ijx8']
batch=['dqmclut9','dqayy10r','dqguzbbl','dqnprl2d','dqmdwhxz']
deco=['dqr295bo','dqqfcdl8','dqtv4ygk','dqrfs5kt']
def geometry(small):
    # tab, height, A, filters, rows, row stride/height, pager, actions
    return (207,28,241,274,305,30,26,548,584) if small else (232,32,270,308,344,35,31,628,669)
def panel(small):
    defs=[];gui=[]
    Y,H,A,K,R,dy,rh,F,Q=geometry(small)
    X=-668
    def add(key,test,do='',allow='always = yes'):
        defs.append(button(n(key),test,do,allow))
    def put(key,x,y,width,h,style,bt='',tt='',fx='',passive=False,left=False):
        line=element(n(key),x,y,width,h,style,n(bt) if bt else '',n(tt) if tt else '',fx,passive)
        if left:line=line.replace(' alwaysTransparent=yes}', ' format=left alwaysTransparent=yes}')
        gui.append(line)
    def hint(k,test,y,text):
        add(k,test)
        put(k,X,y,866,H,'band',text,passive=True)
    opsgate=ops();panel=call('panel');access=call('access');ready=call('ready');live=call('live')
    add('ops',opsgate);add('panel',panel);add('live',live)
    for k,label,gate,action,x,l in [('open','list',opsgate,'begin',X,181),('other','other',panel,'leave',X+187,192)]:
        add(k,gate,cond(gate,join('dtp_disarm = yes',fr(call(action)))))
        put(k,x,Y,l,H,'btn',label,label+'_tt')
        put(k+'_on',x,Y,l,H,'btn_on',label,fx=n('panel' if k=='open' else 'ops'),passive=True)
    gate=join(panel,back())
    add('return',gate,cond(join(gate,can()),join('dtp_disarm = yes',fr('dtp_nv_return = yes dtp_vsync = yes'))),
        'custom_tooltip = { fail_text = dtp_need_perm_fleet '+can()+' }')
    put('return',-283,Y,481,H,'btn_win','return','return_tt')
    # A and B have different controls. The latter is still in the top card.
    open_source=join(view(),can())
    route=fr(join(sv('dtp_act',3),'dyth6y12 = yes country_event = { id = dtp.29999 }'))
    add('empire',open_source,cond(open_source,route))
    put('empire',-112,A,149,H,'btn_go','empire','empire_tt')
    add('refresh',access,cond(ready,join('dtp_disarm = yes',fr(call('refresh')))),
        'custom_tooltip = { fail_text = dtp_nv_missing '+ready+' }')
    put('refresh',43,A,155,H,'btn','refresh','refresh_tt')
    for p in seats:
        key='name'+str(p)
        add(key,join(open_source,in_slot(p),ex(tc(p))))
        put(key,X,A,428,H,'band',key,passive=True)
    put('count',-234,A,116,H,'field','count',fx=n('live'),passive=True)
    hint('noseat',join(view(),fr('dwukni4p = yes'),inv('dtp_v_seat = yes')),R,'seat')
    hint('none',join(access,inv(ready)),R,'missing')
    hint('moved',join(ready,inv(live)),R,'moved')
    hint('empty',join(live,fr(val('n',0))),R,'empty')
    for f,x,width in [(0,-668,100),(1,-562,142),(2,-414,163)]:
        key='f'+str(f);gate=join(live,fr(inv(val('kind',f))))
        add(key,gate,cond(gate,join('dtp_disarm = yes',fr(join(setv('kind',f),call('refresh'))))))
        add(key+'_on',join(live,fr(val('kind',f))))
        put(key,x,K,width,rh,'btn',key,key+'_tt')
        put(key+'_on',x,K,width,rh,'btn_on',key,passive=True)
    for key,x,width in [('sys',-213,207),('ships',0,99),('status',103,89)]:
        put(key,x,K,width,rh,'label',key,fx=n('live'),passive=True,left=key=='sys')
    # The system promotion is drawn only when the fleet actually has one.
    # An unlocated fleet remains selectable. Only one hit area per row.
    for j in rows:
        y=R+(j-1)*dy
        for p in seats:
            key=row(p,j);k=key[len('dtp_nv_'):]
            gate=valid(p,j)
            pick=join('dtp_disarm = yes',at(key,'dtp_set_tf = yes'),fr(join(cond(flag('back'),call('return')),'dtp_vsync = yes')))
            add(k,gate,cond(gate,pick))
            put(k,X,y,866,rh,'btn',tt=k+'_tt')
            put(k+'_label',-528,y,305,rh,'label',k,fx=key,passive=True,left=True)
            sk=k+'_sys'
            add(sk,join(gate,at(key,'exists = solar_system')))
            put(sk,-213,y,207,rh,'label',sk,passive=True,left=True)
        suf=str(j)
        occupied=join(live,fr(val('i',j,'>=')))
        line=OR(*[valid(p,j)for p in seats])
        add('row'+suf,join(occupied,line))
        gui.append('effectbuttonType={name="dtp_nv_ico'+suf+'" position={x=-656 y='+str(y+(rh-20)//2)+'} size={x=20 y=20} quadTextureSprite="GFX_ship_size_military_8" scale=0.68 effect="dtp_nv_row'+suf+'" alwaysTransparent=yes}')
        for k,x,width,condition in [
            ('selected',-630,96,OR(*[AND(valid(p,j),ex(tf(p)),at(row(p,j),same(tf(p))))for p in seats])),
            ('outside',-213,207,OR(*[AND(valid(p,j),at(row(p,j),inv('exists = solar_system')))for p in seats])),
            ('combat',103,89,OR(*[AND(valid(p,j),at(row(p,j),'is_in_combat = yes')) for p in seats]))]:
            add(k+suf,join(occupied,condition))
            put(k+suf,x,y,width,rh,'label',k,passive=True,left=k=='outside')
        put('qty'+suf,0,y,99,rh,'label','qty'+suf,fx=n('row'+suf),passive=True)
        put('mark'+suf,X+2,y+3,4,rh-6,'accent',fx=n('selected'+suf),passive=True)
        lost=join(occupied,inv(line))
        add('lost'+suf,lost,cond(join(lost,ready),join('dtp_disarm = yes',fr(call('refresh')))))
        put('lost'+suf,X,y,866,rh,'btn_warn','lost','lost_tt')
    for key,sign,check,x in [('prev',-1,val('skip',N,'>='),X),('next',1,flag('more'),34)]:
        step=join(inc('skip',sign*N),inc('page',sign),call('scan'))
        allowed=fr(check)
        add(key,live,cond(join(live,allowed),join('dtp_disarm = yes',fr(step))),allowed)
        put(key,x,F,164,H,'btn',key,key+'_tt')
    for k,c in [('page',inv(flag('back'))),('returning',join(flag('back'),inv(flag('busy')))),('busy',flag('busy'))]:
        add(k,join(live,fr(c)))
        put(k,-498,F,526,H,'label',k,passive=True)
    # Show F and its owner in the builder even when the roster has closed.
    # Reuse the translations from the existing recipient cards.
    ed='dztj76tf = yes'
    add('head',join(ed,inv(AND(can(),'dtp_has_tf = yes'))))
    for p in seats:
        for tag,exists in [('own','exists = owner'),('free',inv('exists = owner'))]:
            add('head'+str(p)+tag,join(ed,can(),in_slot(p),ex(tf(p)),at(tf(p),exists)))
    # Guidance for the existing empire-wide actions remains separate from F.
    for key,y in [('cap_hint',358 if small else 409),('batch_hint',431 if small else 493),
                  ('manual_hint',498 if small else 572),('target_hint',545 if small else 625)]:
        put(key,X,y,866,H,'band'if key=='target_hint'else 'label',key,fx=n('ops'),passive=True)
    return '\n'.join(defs),'\n'.join(gui)

def rect(line,x,y,w,h):
    return re.sub(r'position=\{x=-?\d+ y=\d+\} size=\{x=\d+ y=\d+\}',
             'position={x=%s y=%s} size={x=%s y=%s}'%(x,y,w,h),line)
def main_gui(g,small):
    b,layout=panel(small)
    Y,H,A,K,R,dy,rh,F,Q=geometry(small)
    t=273 if small else 308
    positions={k:(-668+218*i,Q,212,H) for i,k in enumerate(single)}
    positions.update(dict(dqarljfg=(-283,Y,481,H),dqdo0lrv=(-668,469 if small else 537,866,24),
       dqr295bo=(-674,t,878,194 if small else 226),dqqfcdl8=(-668,t+8,3,16 if small else 18),
       dqtv4ygk=(-668,t+(26 if small else 30),866,2),dqrfs5kt=(-658,t+2,856,21 if small else 24)))
    for i,k in enumerate(batch[:3]):
        x=-668+290*i;y=312 if small else 354
        positions[k]=(x,y,284,H)
        positions['dtp_v41_'+k]=(x+6,y+(H-20)//2,20,20)
    for i,k in enumerate(batch[3:]):positions[k]=(-668+436*i,395 if small else 449,430,H)
    results=[]
    for line in g.splitlines():
        p=re.search(r'name="(\w+)"',line)
        k=p[1] if p else ''
        if k in positions:
            line=rect(line,*positions.pop(k))
            if k in deco:
                line=sub1(line,'effect="dqu33afm"','effect="dtp_nv_ops"')
                if k=='dqrfs5kt':line=sub1(line,'buttonText="dqrfs5kt"','buttonText="dtp_nv_batch"')
        results.append(line)
        if k=='dqarljfg':results.append(layout)
    assert not positions,positions
    return '\n'.join(results)+('\n' if g.endswith('\n') else ''),b

def editor_gui(s,small):
    anchor=re.search(r'(?ms)^containerWindowType = \{\n\s*name = "dtp_edopt_close".*?^\t\}',s)[0]
    new=anchor.replace('dtp_edopt_close','dtp_edopt_fleets').replace('GFX_dtp_btn_danger','GFX_dtp_btn_go')
    s=sub1(s,anchor,new+'\n'+anchor)
    first=s.index('name = "dtp_ed_win_14"')
    last=s.find('name = "dtp_ed_win_',first+28)
    if last<0:last=len(s)
    a='size = { x = 194 y = '+str(476 if small else 580)+' }'
    height=(26 if small else 32)*19+4
    section=sub1(s[first:last],a,'size = { x = 194 y = '+str(height)+' }')
    title=next(line for line in section.splitlines() if 'name="dqy7jbu0"'in line)
    detail=next(line for line in section.splitlines() if 'name="dqyyt4q5"'in line)
    section=sub1(section,title,title.replace('size={x=500','size={x=256'))
    header=[sub1(detail,'effect="dqo0npfa"','effect="dtp_nv_head"')]
    for p in seats:
        for tag in ('own','free'):
            k=n('head'+str(p)+tag)
            header.append('\\t\\t\\t'+element(k,533,82 if small else 99,483,22 if small else 26,'label',k,passive=True))
    section=sub1(section,detail,'\\n'.join(header))
    return s[:first]+section+s[last:]

def editor_events(s):
    first=s.index('\tid = dtp.1974\n')
    end=s.index('\n}',first)
    anchor='\toption = {\n\t\tname = dtp_edopt_close\n'
    new='''\toption = {
\t\tname = dtp_edopt_fleets
\t\tcustom_gui = "dtp_edopt_fleets"
\t\tcustom_tooltip = dtp_nv_editor_tt
\t\ttrigger = { is_ai = no dwukni4p = yes dtp_v_seat = yes }
\t\thidden_effect = {
\t\t\tdtp_disarm = yes
\t\t\tremove_country_flag = dtp_ed_open
\t\t\tif = {
\t\t\t\tlimit = { is_ai = no dwukni4p = yes dtp_v_seat = yes check_variable = { which = dtp_edtab value = 14 } }
\t\t\t\tset_country_flag = dtp_open
\t\t\t\tset_variable = { which = dtp_tab value = 6 }
\t\t\t\tdtp_nv_begin = yes
\t\t\t\tset_country_flag = dtp_nv_back
\t\t\t}
\t\t\tdtp_vsync = yes
\t\t}
\t}
'''
    return s[:first]+sub1(s[first:end],anchor,new+anchor)+s[end:]


def dispatcher(s):
    starter='hidden_effect = { from = { set_variable = { which = dtp_tab value = 6 } } }'
    s=sub1(s,starter,starter[:-4]+' dtp_nv_begin = yes } }')
    before='if = { limit = { NOT = { '+cmd(7)+' } } dxgtkrc = yes }'
    s=sub1(s,before,cond(inv(OR(cmd(7),cmd(8))),'dxgtkrc = yes'))
    i=s.index('\tid = dtp.30002\n');j=s.index('\tid = dtp.30003\n')
    a=s[i:j]
    # Do not silently substitute the operator for an extinct A or B.
    band=AND(cv('dtp_act',259,'>='),cv('dtp_act',271,'<='))
    a=sub1(a,'\n\t\t\tdxgtkrc = yes\n','\n\t\t\t'+cond(inv(band),'dxgtkrc = yes')+'\n')
    reset='\t\tif = { limit = { from = { check_variable = { which = dtp_dis value = 1 } } } dtp_disarm = yes }'
    reject=join(sv('dtp_rc',14),cond(cmd(270),sv('dtp_rc',15)),sv('dtp_rr',2),sv('dtp_act',-1))
    invalid=OR(AND(OR(cmd(269),cmd(270),cmd(271)),inv(call('confirm'))),
               AND(cv('dtp_act',263,'>='),cv('dtp_act',266,'<='),inv(ops())))
    a=sub1(a,reset,'\t\t'+cond(fr(invalid),fr(reject))+'\n'+reset)
    for k,target in [('fl_tr',join(ex('dtp_f'),ex('dtp_r'))),('fl_del',ex('dtp_f')),
                     ('mass_fl',join(ops(),ex('dtp_t'),ex('dtp_r'),at('dtp_t',inv(same('dtp_r')))))]:
        arm='set_country_flag = dtp_arm_'+k
        a=sub1(a,'hidden_effect = { '+fr(arm)+' }',
               'hidden_effect = { '+cond(join(view(),can(),target),fr(join(arm,call('snapshot'))))+' }')
    return s[:i]+a+s[j:]

def old_buttons(m):
    gates={k:ops() for k in batch}
    gates['dqarljfg']=inv(back())
    def change(a):
        if a[1] not in gates:return a[0]
        return sub1(a[0],'potential = {','potential = { '+gates.pop(a[1]))
    for f in (m/'common/button_effects').glob('dtp_buttons*.txt'):
        s=rd(f);q=re.sub(r'(?ms)^(\w+) = \{.*?^\}',change,s)
        if q!=s:save(f,q)
    assert not gates,gates

def upgrade(mods):
    m=mods[0]
    assert 'version="'+OLD+'"' in rd(m/'descriptor.mod')
    f=m/'events/dtp_dispatch_01.txt'
    save(f,dispatcher(rd(f)))
    f=m/'events/dtp_events.txt'
    save(f,editor_events(rd(f)))
    old_buttons(m)
    f=m/'common/scripted_effects/dtp_scripted_effects_03.txt'
    header='dtp_vsync = {\n\toptimize_memory'
    leave=cond(join(flag('open'),OR(inv('has_country_flag = dtp_open'),inv(cv('dtp_tab',6)))),call('leave'))
    save(f,sub1(rd(f),header,header+'\n    '+leave))
    f=m/'common/scripted_effects/dtp_scripted_effects.txt'
    header='dtp_v_new_seat = {\n    optimize_memory'
    flags=join(*[off(k) for k in ('open','back','busy','more','pending','owned')])
    s=sub1(rd(f),header,header+'\n    '+clear_page('$N$')+'\n    '+clear_locks('$N$')+'\n    '+flags)
    for key in ('dtp_disarm','dtp_set_tf'):
        head=key+' = {\n\toptimize_memory'
        drop=' '.join('remove_country_flag = dtp_arm_'+k for k in ('fl_tr','fl_del','mass_fl')) if key=='dtp_set_tf' else ''
        s=sub1(s,head,head+'\n    '+fr(cond(flag('pending'),join(drop,slot('unlock',n('lockslot')),off('pending'),off('owned'),setv('lockslot',0)))))
    save(f,s)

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
    write_strings(m,'dtp_fleets',labels)
    small='name="dqsy9yxc" position={x=-890 y=56} size={x=1100 y=619}' in rd(m/'interface/dtp_planet_editor.gui')
    b=None
    for mod in mods:
        f=mod/'interface/dtp_planet_editor.gui'
        if f.is_file():
            g,buttons=main_gui(rd(f),small)
            assert b in (None,buttons)
            b=buttons;save(f,g)
        f=mod/'interface/dtp_editor_windows.gui'
        if f.is_file():save(f,editor_gui(rd(f),small))
        for f in (mod/'descriptor.mod',mod.parent/(mod.name+'.mod'),mod/'README.txt'):
            if not f.is_file():continue
            text=rd(f).replace(OLD,V)
            if f.name=='README.txt':
                text=re.sub(r'(?m)^.*Элементы управления «Прицел».*$',V+' • В разделе «Флот» доступен список «Флоты A». Откройте его также из конструктора «Флот и армии». Скрипты и переводы входят в основной мод той же версии.',text)
            save(f,text)
    a,t=state()
    for d,content in [('scripted_effects',a),('scripted_triggers',t),('button_effects',b)]:
        path=m/'common'/d/'dtp_fleets.txt'
        assert not path.exists()
        assert content.count('{')==content.count('}')
        save(path,'# DTP 12.8.6 | generated by tools/fleets86.py\n'+content)
    f=m/'tools/test_native_icons.py'
    if f.is_file():save(f,rd(f).replace("'"+OLD+"'","'"+V+"'"))
    f=m/'tools/gen3.py'
    if f.is_file() and '"fleets86.py"' not in rd(f):
        save(f,sub1(rd(f),'"memory84.py", "planets85.py"','"memory84.py", "planets85.py", "fleets86.py"').replace('# DTP 12.8.5. On a clean target','# DTP 12.8.6. On a clean target'))
    print(json.dumps(dict(compact=small,rows=N,seats=len(seats),new_labels=len(labels),updated_labels=len(old),fleet_loops=a.count('every_owned_fleet = {'))))
if __name__=='__main__':upgrade([Path(k)for k in sys.argv[1:]])
