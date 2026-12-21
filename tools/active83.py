#!/usr/bin/env python3
"""DTP 12.8.3. Apply once to Standard or Compact after fix129.py.
Read current country, planet and fleet effects. No reward history or daily pulse."""
from pathlib import Path
import re,sys,collections
from review42 import rd,save,sub1,block,cv,sv,element,langidx,write_strings,pos
from gifts70 import catalog,fr,cond,choice,OR,AND,inv,define,per,perm,cmd,roles,allrights,base,vseat,has,owned,seen,runat
O='12.8.2'
V='12.8.3'
N=6
slots=range(1,N+1)
seats=range(1,17)
def v(k,n,op='='):return cv('dtp_a_'+k,n,op)
def s(k,n):return sv('dtp_a_'+k,n)
def inc(k,n=1):return 'change_variable = { which = dtp_a_'+k+' value = '+str(n)+' }'
def target(j):return 'dtp_a_r_$P$_'+str(j)
def exists(k):return 'exists = event_target:'+k
def clear(k):return cond(exists(k),'clear_global_event_target = '+k)
def keep(k):return 'save_global_event_target_as = '+k
def at(k,b):return 'event_target:'+k+' = { '+b+' }'
def seatcall(k,sel='dtp_pidx'):
    return choice([(cv(sel,p),k+' = { P = '+str(p)+' }') for p in seats])
def join(*a):return ' '.join(x for x in a if x)
def call(k):return k+' = { P = $P$ }'
view='dtp_a_view = yes'
live='dtp_a_live = yes'
plain=fr(v('armed',0))
pending=fr(v('armed',0,'>'))
def livekey(p):return 'dtp_a_owner_'+str(p)
def effectdata(rows,ids):
    a=[];t=[]
    def effect(k,b):a.append(define('dtp_a_'+k,b))
    def trig(k,b):t.append(define('dtp_a_'+k,b))
    trig('view',fr(join(base,cv('dtp_tab',20))))
    trig('live',join(view,vseat,fr(join('has_country_flag = dtp_a_open',v('seat','dtp_pidx'),roles)),OR(*[AND(fr(cv('dtp_pidx',p)),exists(livekey(p)),fr('is_same_value = event_target:'+livekey(p))) for p in seats])))
    # Effects are split by role. A filter never grants access to the other categories.
    for c in range(1,5):
        bucket=[r for r in rows if r.cat==c]
        trig('found'+str(c),owned(c,OR(*(has(r) for r in bucket))))
    for j in slots:
        ready=OR(*[AND(fr(cv('dtp_pidx',p)),exists(target(j).replace('$P$',str(p)))) for p in seats])
        trig('line'+str(j),join(view,fr(v('id'+str(j),0,'>')),live,ready,OR(*[AND(fr(v('c'+str(j),c)),fr(perm(c))) for c in range(1,5)])))
    owner=livekey('$P$')
    effect('clean','\n    '.join([clear(target(j)) for j in slots]+[clear(owner),clear('dtp_a_pin_$P$')]))
    effect('release',cond(join(exists(owner),'is_same_value = event_target:'+owner),call('dtp_a_clean')))
    effect('leave',seatcall('dtp_a_release','dtp_a_seat')+'\n    remove_country_flag = dtp_a_open '+s('armed',0)+' '+s('chosen',0))
    # Only the operator stores rows. No flags/variables on recipients. One pair
    # per empire and effect, even when the owner has many affected planets.
    low=cond(v('new',0),inc('empires')+' '+s('new',1))
    take=join(inc('n'),inc('offset'),low)
    cases=[]
    for j in slots:
        suffix=str(j)
        values=join(s('id'+suffix,'$I$'),s('c'+suffix,'$C$'),s('art'+suffix,'$K$'),s('pct'+suffix,'$T$'))
        cases.append((fr(v('offset',j)),join('save_event_target_as = dtp_a_local_'+str(j),fr(values))))
    effect('hit',fr(take)+'\n    '+cond(fr(join(v('offset',0,'>'),v('offset',N,'<='))),choice(cases)))
    groups=[]
    for c in range(1,5):
        # OR prefilter skips all individual checks when the bucket is empty.
        body='\n            '.join(cond(seen(r),'dtp_a_hit = { I = %s C = %s K = %s T = %d }'%(r.i,c,ids[r.i],int(r.pct)))for r in rows if r.cat==c)
        groups.append(cond(join(fr(join(perm(c),OR(v('filter',0),v('filter',c)))),'dtp_a_found'+str(c)+' = yes'),'\n            '+body+'\n        '))
    effect('read',fr(s('new',0))+'\n        '+'\n        '.join(groups))
    reset=join(s('armed',0),s('chosen',0),s('n',0),s('offset',0),s('empires',0),'subtract_variable = { which = dtp_a_offset value = dtp_a_skip }')
    reset+=' '+'\n    '.join(join(s('id'+str(j),0),s('c'+str(j),0),s('art'+str(j),0))for j in slots)
    # A-only skips every_country entirely. All references are local to a seat.
    # Keep the large scanner independent of player number. Bind only the six
    # local results to seat-specific targets once the page has been collected.
    publish=[]
    for j in slots:
        local='dtp_a_local_'+str(j)
        publish.append(cond(join(v('id'+str(j),0,'>'),exists(local)),at(local,keep(target(j)))))
    effect('publish',join(call('dtp_a_clean'),keep(owner),'\n    '.join(publish)))
    count=join(s('pages','dtp_a_n'),'divide_variable = { which = dtp_a_pages value = '+str(N)+' } ceiling_variable = dtp_a_pages')
    effect('scan',reset+'\n    '+
        cond(v('only',1),cond(exists('dtp_t'),at('dtp_t',cond('dx0wny0 = yes','dtp_a_read = yes'))))+
        '\n    else = { every_country = { limit = { dx0wny0 = yes } dtp_a_read = yes } }\n    '+count+'\n    '+seatcall('dtp_a_publish'))
    first=join(s('skip',0),s('page',1))
    rescan=('dtp_a_scan = yes'+'\n    '+cond(join(v('offset',0,'<='),v('skip',0,'>')),join(first,'dtp_a_scan = yes')))
    refresh='set_country_flag = dtp_a_update'
    # No reusing grant payloads. Validate the allowlist, role, owner and modifier
    # at confirmation time. The operator cannot remove native modifiers.
    revoke=[]
    for r in rows:
        valid=join(fr(join(v('chosen',r.i),perm(r.cat))),seen(r))
        action=runat(r.cat,cond(has(r),'remove_modifier = '+r.key))
        revoke.append((valid,join(action,fr(s('out',1)))))
    effect('revoke',choice(revoke))
    pin='dtp_a_pin_$P$'
    review=[]
    for j in slots:
        key=target(j)
        valid=join(cmd(920+j),'dtp_a_line'+str(j)+' = yes',exists(key),at(key,'dx0wny0 = yes'))
        review.append((valid,join(clear(pin),at(key,keep(pin)),s('chosen','dtp_a_id'+str(j)),s('group','dtp_a_c'+str(j)),s('armed',j),s('out',0))))
    effect('arm',choice(review))
    bound=OR(*[AND(v('armed',j),v('chosen','dtp_a_id'+str(j)),exists(target(j)),at(target(j),'is_same_value = event_target:'+pin)) for j in slots])
    same=OR(v('only',0),AND(exists('dtp_t'),at(pin,'is_same_value = event_target:dtp_t')))
    log=join(sv('dtp_last_code',127),sv('dtp_last_ok',1),sv('dtp_v_last',1),'dtp_u_push = yes')
    confirm=(s('out',2)+'\n    '+cond(join(exists(pin),bound,same),
        at(pin,cond('dx0wny0 = yes','dtp_a_revoke = yes')))+'\n    '+cond(v('out',1),log)+'\n    '+refresh)
    actions=[(cmd(901),refresh)]
    for c in range(5):actions.append((join(cmd(902+c),perm(c) if c else ''),join(first,s('filter',c),refresh)))
    actions.extend([(cmd(907),join(first,s('only',1),refresh)),(cmd(908),join(first,s('only',0),refresh)),
        (join(cmd(909),v('skip',0,'>')),join(inc('skip',-N),inc('page',-1),refresh)),
        (join(cmd(910),v('offset',N,'>')),join(inc('skip',N),inc('page'),refresh)),
        (join(cmd(911),v('armed',0,'>')),join(clear(pin),s('armed',0),s('chosen',0))),
        (join(cmd(912),v('armed',0,'>')),confirm),
        (join(cv('dtp_u_cmd',921,'>='),cv('dtp_u_cmd',920+N,'<=')),call('dtp_a_arm'))])
    effect('buttons',s('out',0)+'\n    '+choice(actions)+'\n    '+cond('has_country_flag = dtp_a_update',join('remove_country_flag = dtp_a_update',rescan)))
    start=join(sv('dtp_tab',20),'set_country_flag = dtp_a_open',s('seat','dtp_pidx'),s('out',0),s('filter',0),s('only',0),first,'dtp_a_scan = yes')
    route=(choice([(join(cmd(900),vseat,fr(roles)),start),(live,seatcall('dtp_a_buttons'))]))
    return '\n'.join(a),'\n'.join(t),route


def language():
    L={}
    def add(k,*z):L['dtp_a_'+k]=z
    add('home','Активные бонусы','Active bonuses','生效中的加成')
    add('home_tt','Показать действующие эффекты DTP по державам. Включает штрафы и доход. A и B не изменятся.','List current DTP effects by empire, including penalties and monthly income. A and B stay selected.','按帝国查看生效中的 DTP 加成、惩罚和月收入。不会更改 A 和 B。')
    add('title','§YАктивные бонусы§!     •     Державы  §G[From.dtp_a_empires]§!     •     Эффекты  §G[From.dtp_a_n]§!','§YActive bonuses§!     |     Empires  §G[From.dtp_a_empires]§!     |     Effects  §G[From.dtp_a_n]§!','§Y生效中的加成§!    |    帝国  §G[From.dtp_a_empires]§!    |    效果  §G[From.dtp_a_n]§!')
    add('refresh','Обновить','Refresh','刷新')
    add('refresh_tt','Заново проверить, какие эффекты ещё действуют. Сбросить выбор строки. Закрытая панель ничего не пересчитывает.','Recheck active effects and clear the highlighted row. The list does not refresh in the background.','重新检查仍在生效的效果并取消选择。列表不会在后台刷新。')
    add('recover','Открыть список заново','Reopen list','重新打开列表')
    add('recover_tt','Проверить место игрока и права заново. Предыдущий выбор будет сброшен.','Recheck seat and permissions. Discard the old selection.','重新检查玩家席位与权限。清空旧选择。')
    add('fault','Доступ изменился. Откройте список заново, если у вас остались права.','Access changed. Reopen this list if you still have permission.','权限已变更。如仍有权限，请重新打开列表。')
    add('empty','§YНет активных эффектов DTP по этому фильтру.§!','§YNo active DTP effects match this filter.§!','§Y当前筛选条件下没有生效的 DTP 效果。§!')
    add('empty_note','Выберите «Все эффекты» или откройте «Быстрые выдачи» вверху.','Choose All effects or open Quick grants above.','选择“全部效果”或打开上方的“快速发放”。')
    add('head0','§YДержава§!','§YEmpire§!','§Y帝国§!')
    add('head1','§YОбласть§!','§YScope§!','§Y作用范围§!')
    add('head2','§YДействующий эффект§!','§YActive effect§!','§Y当前效果§!')
    add('cat1','§YДержава§!','§YEmpire§!','§Y帝国§!')
    add('cat2','§GПланеты§!','§GPlanets§!','§G行星§!')
    add('cat3','§BФлоты§!','§BFleets§!','§B舰队§!')
    add('cat4','§HДоход в месяц§!','§HMonthly income§!','§H月收入§!')
    for c,group in enumerate([('Все эффекты','All effects','全部效果'),('Державы','Empires','帝国'),('Планеты','Planets','行星'),('Флоты','Fleets','舰队'),('Доход','Income','收入')]):
        add('f'+str(c),*group)
        add('f'+str(c)+'_tt',*[(a+b+d) for a,b,d in zip(('Показать категорию «','Filter by ','查看“'),group,('». Список зависит от ваших прав. Выделение сбросится.','. Only permitted effects are shown. Clears selection.','”。仅显示权限范围内的效果，并取消选择。'))])
    add('only','Только A','Only A','仅 A')
    add('only_tt','Оставить в списке только державу A. Если она не выбрана, список будет пуст. Цели A и B не меняются.','Only show A. If A is missing, the list is empty. This does not change A or B.','只查看帝国 A。未选定 A 时列表为空，不会改变 A 或 B。')
    add('everyone','A  •  снять фильтр','A  |  Show all','A  |  显示全部')
    add('everyone_tt','Снять фильтр по A. Проверить все доступные державы, включая ИИ.','Clear the A filter and check all eligible empires, including AI.','取消 A 筛选，检查包括 AI 在内的所有符合条件的帝国。')
    add('page','Страница  §Y[From.dtp_a_page]§! / [From.dtp_a_pages]','Page  §Y[From.dtp_a_page]§! / [From.dtp_a_pages]','第  §Y[From.dtp_a_page]§! / [From.dtp_a_pages]  页')
    add('prev','<   Назад','<   Back','<   上一页')
    add('next','Далее   >','Next   >','下一页   >')
    add('prev_tt','Проверить предыдущие шесть строк. Недоступно на первой странице.','Recheck the previous six rows. Unavailable on page one.','检查前六行。首页不可用。')
    add('next_tt','Проверить следующие шесть строк. Недоступно в конце списка.','Recheck the next six rows. Unavailable at the end of the list.','检查后六行。到达末页时不可用。')
    add('row_tt','Выделить этот эффект для снятия только у указанной державы. Понадобится подтверждение. Каждая строка объединяет все её объекты с этим эффектом.','Select this effect for removal from this empire only. Requires confirmation. Each row groups all of its affected objects.','选择要从该帝国移除的效果。需要另行确认。一行汇总该帝国所有带有该效果的对象。')
    add('info','Выберите строку для снятия. Один эффект на нескольких планетах или флотах показан один раз.','Select a row to remove an effect. Multiple affected planets or fleets of one empire share one row.','选择一行以移除效果。同一帝国的多个行星或舰队具有同一效果时只显示一行。')
    add('scope','§gТолько эффекты DTP. Разовые ресурсы и обычные игровые модификаторы сюда не входят.§!','§gDTP effects only. One-time resources and native modifiers are excluded.§!','§g仅列出 DTP 效果，不包含一次性资源和原版修正。§!')
    add('warn1','§HСнять выделенный эффект с этой державы?§! Другие державы сохранят свои бонусы.','§HRemove this empire effect?§! Other empires will keep their bonuses.','§H移除该帝国的选中效果？§! 其他帝国的加成不受影响。')
    add('warn2','§HСнять выделенный эффект со всех затронутых планет этой державы?§!','§HRemove the highlighted effect from every affected planet of this empire?§!','§H从该帝国所有带有此效果的行星上移除选中的效果？§!')
    add('warn3','§HСнять выделенный эффект со всех затронутых флотов этой державы?§!','§HRemove the highlighted effect from every affected fleet of this empire?§!','§H从该帝国所有带有此效果的舰队上移除选中的效果？§!')
    add('warn4','§HПрекратить ежемесячный эффект?§! Ресурсы, уже поступившие на склад, сохранятся.','§HStop this monthly effect?§! Resources already received stay in storage.','§H停止该月度效果？§! 已经入库的资源不受影响。')
    add('cancel','Отмена','Cancel','取消')
    add('cancel_tt','Снять выделение. Ничего не изменится.','Clear the selection without changing any effects.','取消选择，不改变任何效果。')
    add('confirm','Снять эффект','Remove effect','移除效果')
    add('confirm_tt','Снять только выделенный эффект у указанной державы. Права и наличие эффекта проверяются повторно. Автоматической отмены нет.','Remove the highlighted effect from this empire only. Rechecks permissions and the effect. No automatic undo.','只移除该帝国高亮的效果。再次验证权限与效果是否存在。无法自动撤销。')
    add('ok','§GЭффект снят. Список обновлён.§!','§GEffect removed. List refreshed.§!','§G效果已移除，列表已刷新。§!')
    add('stale','§HЦель, права или эффект изменились. Ничего не снято.§!','§HTarget, permission or effect changed. Nothing removed.§!','§H目标、权限或效果发生变化。未移除任何效果。§!')
    add('need','Проверьте права, выбранную строку и доступность страницы.','Check access, selection and page availability.','请检查权限、选中行以及页码。')
    return L

def othertext():
    return {
    'dtp_g_home':('Быстрые выдачи','Quick grants','快速发放'),
    'dtp_g_home_tt':('Выберите величину, срок и эффект, затем отметьте получателей. Все текущие эффекты DTP по державам видны в «Активных бонусах».','Choose an amount, duration and effect, then select recipients. Open Active bonuses to see current DTP effects by empire.','设置数值、时长与效果，再选择接收者。可在“生效中的加成”中按帝国查看当前 DTP 效果。'),
    'dtp_g_active':('Снять по эффекту','Remove by effect','按效果移除'),
    'dtp_g_entry_tt':('Для выдачи отметьте получателей. В режиме «Снять по эффекту» выберите эффект и проверьте список держав. Число справа показывает державы, включая ИИ. Повторный эффект DTP заменяется.','Select recipients to grant. In Remove by effect, choose an effect to review its holders. Counts include AI empires. A repeated DTP effect replaces the old one.','发放时请勾选接收者。在“按效果移除”中选择效果以查看持有者。右侧帝国数包含 AI。重复的 DTP 效果会被替换。'),
    'dq3tq2j3':('§GПомощник§!','§GAssistant§!','§G助手§!'),
    'dqwqyka4':('§RНет прав§!','§RNo access§!','§R无权限§!'),
    'dql7arpb':('§RПринуд.§!','§RForce§!','§R强制模式§!'),
    }


def panel(rows,l,sprites):
    geo=[];buttons={};pairs={};ids={}
    for r in rows:
        text=r.names
        if r.key in ('dtp_uc_output','dtp_up_output'):text=('Выработка от должностей','Resources from jobs','岗位资源产出')
        identity=(text,sprites[r.i])
        ids[r.i]=pairs.setdefault(identity,r.i)
    def control(n,x,y,w,h,style,pot,code=0,bt=None,tt=None,allow='',icon=''):
        key='dtp_a_'+n
        caption='dtp_a_'+(bt or n) if bt!='' else ''
        tip='dtp_a_'+(tt or n)+'_tt' if code else ''
        assert (not tip or tip in l) and (not caption or caption in l), (tip,caption)
        if allow:allow='custom_tooltip = { fail_text = dtp_a_need '+allow+' }'
        action='hidden_effect = { '+fr(sv('dtp_u_cmd',code)+' country_event = { id = dtpu.1 }')+' }' if code else ''
        assert key not in buttons
        buttons[key]=key+' = {\n    potential = { '+pot+' }\n    allow = { '+(allow or 'always = yes')+' }\n    effect = { '+action+' }\n}\n'
        geo.append((key,x,y,w,h,style,caption,tip,key,not code))
        if icon:geo.append((key+'_ico',x-34,y+(h-26)//2,26,26,icon,'','',key,True))
    control('home',-132,66,170,35,'btn',fr(join(base,roles)),900,allow=vseat)
    control('active_line',-128,99,162,2,'accent',join(view,fr(roles)),bt='')
    control('grant_line',-292,99,150,2,'accent',join('dtp_g_view = yes',fr(roles)),bt='')
    control('fault',-668,221,866,56,'band',join(view,inv(live)))
    control('recover',-356,290,242,40,'btn_go',join(view,inv(live)),900,allow=vseat+' '+fr(roles))
    control('title',-668,106,696,39,'band',live)
    control('refresh',34,106,164,39,'btn_key',live,901)
    for i,(x,w) in enumerate([(-668,144),(-518,132),(-380,130),(-244,118),(-120,124)]):
        for on in (True,False):
            k='f'+str(i)
            control(k+('_on' if on else ''),x,152,w,36,'btn_on' if on else 'btn',join(live,fr(v('filter',i) if on else inv(v('filter',i)))),902+i,k,k,fr(perm(i)) if i else '')
    control('only',12,152,186,36,'btn_key',join(live,fr(v('only',0))),907)
    control('everyone',12,152,186,36,'btn_on',join(live,fr(v('only',1))),908)
    empty=join(live,fr(v('n',0)))
    full=join(live,fr(v('n',0,'>')))
    control('empty',-668,292,866,55,'band',empty)
    control('empty_note',-668,351,866,40,'label',empty)
    for i,(x,w) in enumerate([(-668,367),(-294,147),(-140,338)]):
        control('head'+str(i),x,194,w,30,'label',full)
    for j in slots:
        a=str(j);y=228+(j-1)*50
        on='dtp_a_line'+a+' = yes'
        control('hit'+a,-668,y,866,45,'btn',join(on,fr(inv(v('armed',j)))),920+j,'','row')
        control('hit_on'+a,-668,y,866,45,'btn_on',join(on,fr(v('armed',j))),920+j,'','row')
        for p in seats:
            event=target(j).replace('$P$',str(p))
            name='who'+str(p)+'_'+a
            ref='['+event+'.GetRealName]'
            l['dtp_a_'+name]=(ref,)*3
            # One click target per line. All labels and icons use transparent hit testing.
            pot=join(view,fr(cv('dtp_pidx',p)),on,exists(event))
            control(name,-660,y+2,351,41,'label',pot)
        control('sel'+a,-666,y+3,5,39,'accent',join(on,fr(v('armed',j))),bt='')
        for c in range(1,5):
            for pct in sorted({int(r.pct)for r in rows if r.cat==c}):
                label='cat'+str(c)
                if pct:
                    l['dtp_a_'+label+'pct']=tuple(z+'  §g(%)§!'for z in l['dtp_a_'+label])
                    label+='pct'
                control('c'+a+'_'+label,-294,y+2,147,41,'label',join(on,fr(v('c'+a,c)+' '+v('pct'+a,pct))),bt=label)
        for (names,art),i in pairs.items():
            name='item'+str(i)
            l['dtp_a_'+name]=names
            control('fx'+a+'_'+str(i),-96,y+2,277,41,'label',join(view,fr(v('art'+a,i)),on),bt=name,icon=art)
    control('prev',-668,532,195,34,'btn',full,909,allow=fr(v('skip',0,'>')))
    control('next',3,532,195,34,'btn',full,910,allow=fr(v('offset',N,'>')))
    control('page',-465,532,460,34,'label',full)
    control('info',-668,578,866,40,'band',join(full,plain,fr(v('out',0))))
    for a,key in enumerate(('ok','stale'),1):
        control(key,-668,578,866,40,'band',join(live,plain,fr(v('out',a))))
    control('scope',-668,626,866,36,'label',join(live,plain))
    for c in range(1,5):
        control('warn'+str(c),-668,578,866,40,'band',join(live,pending,fr(v('group',c))))
    # Confirmation uses the exact pinned empire. Never dereference a vanished object.
    for p in seats:
        key='dtp_a_pin_'+str(p)
        n='pin'+str(p)
        l['dtp_a_'+n]=('§Y['+key+'.GetRealName]§!',)*3
        control(n,-668,626,423,38,'field',join(live,pending,fr(cv('dtp_pidx',p)),exists(key)))
    control('cancel',-237,626,176,38,'btn_key',join(live,pending),911)
    control('confirm',-53,626,251,38,'btn_danger',join(live,pending),912)
    def layout(small):
        out=[]
        for k,x,y,w,h,sty,bt,tt,fx,idle in geo:
            if small:
                y=56+round((y-56)*.86);h=round(h*.86)
            if sty.startswith('GFX_'):
                line=element(k,x,y,h,h,'label',fx=fx,passive=True).replace('GFX_dtp_label',sty)
            else:line=element(k,x,y,w,h,sty,bt,tt,fx,passive=idle)
            out.append(line)
        return '\n'.join(out)
    return ids,layout,'\n'.join(buttons.values())

def patch_ui(t,layout):
    small='name="dtp_g_home" position={x=-90 y=65}' in t
    index={'dq8i3rix':(-465,85),'dq3tq2j3':(-465,85),'dqwqyka4':(-465,85),
           'dql7arpb':(-376,73),'dtp_g_home':(-296,158)}
    lines=[]
    for line in t.splitlines():
        m=re.search(r'name="(\w+)"',line)
        if m and m[1] in index:
            line=pos(line,*index.pop(m[1]))
        if m and m[1]=='dq8c2e6w':
            line=pos(line,27,125)
            line=re.sub(r'(size=\{x=125 y=)\d+',lambda a:a[1]+str(54 if small else 63),line)
        lines.append(line)
        if m and m[1]=='dtp_g_home':
            lines.append(layout(small))
    assert not index
    return '\n'.join(lines)+('\n' if t.endswith('\n') else '')
def apply(mods):
    m=mods[0]
    assert V not in rd(m/'descriptor.mod')
    gui=rd(m/'interface/dtp_planet_editor.gui')
    rows=[r for r in catalog(m) if r.cat<=4]
    assert len(rows)==98 and all(r.key.startswith(('dtp_uc_','dtp_up_','dtp_uf_','dtp_inc_'))for r in rows)
    arts={int(k):a for k,a in re.findall(r'name="dtp_g_ico(\d+)".*?quadTextureSprite="(GFX_\w+)"',gui)}
    assert len(arts)==511
    l=language()
    ids,layout,b=panel(rows,l,arts)
    a,t,route=effectdata(rows,ids)
    for sub,content in [('scripted_effects',a),('scripted_triggers',t),('button_effects',b)]:
        path=m/'common'/sub/'dtp_gifts.txt'
        assert 'dtp_a_home =' not in rd(path)
        assert content.count('{')==content.count('}')
        save(path,rd(path).rstrip()+'\n\n# DTP 12.8.3 | tools/active83.py\n'+content+'\n')
    path=m/'events/dtp_workshop.txt'
    anchor='        else_if = { limit = { check_variable = { which = dtp_u_cmd value >= 180 } }'
    # Do not silently default a missing A or B to the operator in the viewer.
    rng=join(cv('dtp_u_cmd',900,'>='),cv('dtp_u_cmd',926,'<='))
    e=sub1(rd(path),'dxxohrp = yes dxgtkrc = yes dxdo31j = yes','dxxohrp = yes '+cond(inv(AND(rng)),'dxgtkrc = yes')+' dxdo31j = yes')
    # Preserve the last editable grant when returning directly from the viewer.
    resume=join(cmd(180),live,'dtp_g_access = yes','is_variable_set = dtp_g_amt','is_variable_set = dtp_g_y')
    setup=join(sv('dtp_tab',19),sv('dtp_g_mode',0),'set_country_flag = dtp_g_fresh remove_country_flag = dtp_g_kneg dtp_g_calc_fix = yes dtp_g_scan = yes')
    save(path,sub1(e,anchor,'        else_'+cond(rng,'\n    '+route+'\n        ')+'\n        else_'+cond(resume,setup)+'\n'+anchor))

    path=m/'common/scripted_effects/dtp_scripted_effects_03.txt'
    anchor='dtp_vsync = {\n\toptimize_memory'
    leave=cond('has_country_flag = dtp_a_open '+OR(inv(base),inv(cv('dtp_tab',20))),'dtp_a_leave = yes')
    save(path,sub1(rd(path),anchor,anchor+'\n    '+leave))
    for f in (m/'localisation').rglob('*.yml'):
        t=rd(f);j=langidx(f.parent)
        o=t
        for key,z in othertext().items():
            t=re.sub('(?m)^ '+key+':0 ".*"$',lambda q:' '+key+':0 "'+z[j]+'"',t)
        for k,n in [('«Выдачи»','«Быстрые выдачи»'),('«Выдачах»','«Быстрых выдачах»'),('Use Grants ','Use Quick grants '),('可用“发放”','可用“快速发放”'),('可在发放中','可在快速发放中'),('§g'+O+'§!','§g'+V+'§!')]:
            t=t.replace(k,n)
        if t!=o:save(f,t)
    write_strings(m,'dtp_active',l)
    for mod in mods:
        f=mod/'interface/dtp_planet_editor.gui'
        if f.exists():save(f,patch_ui(rd(f),layout))
        for f in [mod/'descriptor.mod',mod.parent/(mod.name+'.mod'),mod/'README.txt']:
            if f.is_file():save(f,rd(f).replace(O,V))
    f=m/'tools/test_calc.py'
    if f.is_file() and 'side = 20 if' not in rd(f):
        q=rd(f).replace('        ico=_re.findall(','''        side = 20 if 'name="dtp_g_home" position={x=-296 y=65}' in s else 24
        ico=_re.findall(''').replace('size=\\{x=24 y=24\\}', '''size=\\{x=%s y=%s\\}''').replace("alwaysTransparent=yes',s)","alwaysTransparent=yes'%(side,side),s)")
        save(f,q)
    f=m/'tools/gen3.py'
    if f.is_file() and '"active83.py"' not in rd(f):
        save(f,rd(f).rstrip()+'''

# DTP 12.8.3. On a clean target after upgrade70, including UIOD generation.
for _pass in ("fix128.py", "fix129.py", "active83.py"):
    _process.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), _pass), OUT], check=True)
''')
    for f in (m/'tools').glob('test_*.py'):
        if "'"+O+"'" in rd(f):save(f,rd(f).replace("'"+O+"'","'"+V+"'"))
    print(V,len(rows),'managed effects,',len(set(ids.values())),'distinct label and icon pairs,',len(l),'strings')
if __name__=='__main__':apply([Path(p)for p in sys.argv[1:]])
