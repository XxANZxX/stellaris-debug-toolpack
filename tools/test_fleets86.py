#!/usr/bin/env python3
"""DTP 12.8.6. Offline regression against the emitted clauses. Does not launch Stellaris."""
import collections,re,itertools
from test_orbit import M,rd,parse,obj,defs,B,T,F,actual,Session,controls,compact
from test_quick_marks import Entity
from fleets86 import batch,single,deco,tc,tf,row,own,pin,n,geometry,locale
F.update(defs(M/'common/scripted_effects/dtp_fleets.txt'))
for name in ['dtp_scripted_effects.txt','dtp_scripted_effects_03.txt']:
    for k,v in defs(M/'common/scripted_effects'/name).items():
        if k in ['dtp_set_tf','dtp_disarm','dtp_vsync','dtp_v_new_seat']:F[k]=v
T['dtp_has_tf']=defs(M/'common/scripted_triggers/dtp_scripted_triggers.txt')['dtp_has_tf']
options=[]
for k,o,v in parse(rd(M/'events/dtp_events.txt')):
    if k=='country_event':
        for q,_,args in v:
            if q=='option' and obj(args)['name']=='dtp_edopt_fleets':
                assert obj(v)['id']=='dtp.1974'
                options.append(obj(args))
option,=options
a=rd(M/'events/dtp_dispatch_01.txt').split('id = dtp.30002\n')[1].split('id = dtp.30003\n')[0]
guard,=[parse(line.strip()) for line in a.splitlines() if 'dtp_nv_confirm = yes' in line]
assert a.index('dtp_load = yes')<a.index('dtp_nv_confirm')<a.index('dtp_disarm = yes')
assert 'NOT = { OR = { check_variable = { which = dtp_act value = 7 } check_variable = { which = dtp_act value = 8 } } }' in rd(M/'events/dtp_dispatch_01.txt')
class Fleets(Session):
    def __init__(self):
        super().__init__()
        self.fleets=collections.defaultdict(list);self.visits=[];self.checked=0
        self.a.flags.add('dtp_perm_fleet')
        for u in self.users:u.links['owner_species']=Entity('species','species')
        self.exports=0
    def populate(self,who,count):
        result=[]
        for i in range(count):
            f=Entity('N'+str(i),'fleet')
            f.links.update(owner=who,solar_system=self.space[i%len(self.space)])
            f.size=i+1
            f.flags.update(['is_mobile','mil' if i%2==0 else 'is_civilian'])
            self.fleets[who].append(f);result.append(f)
        return result
    def pred(self,k,v,path):
        x=path[-1]
        if k=='is_owned_by':return x.links.get('owner') is self.scope(v,path)
        if k=='any_country':return any(self.test(v,path+[u])for u in self.users)
        if k=='any_owned_ship':
            assert obj(v)['is_ship_class']=='shipclass_military'
            return 'mil' in x.flags
        if k=='num_ships':
            assert x.kind=='fleet' and v=='0'
            return x.size>0
        if k=='has_fleet_flag':return v in x.flags
        if k in ('is_mobile','is_civilian','is_in_combat'):return (k in x.flags)==(v=='yes')
        return super().pred(k,v,path)
    def run(self,nodes,path):
        chunk=[]
        for node in nodes:
            k,o,v=node
            if k not in ('every_owned_fleet','export_trigger_value_to_variable','clear_variable'):
                chunk.append(node);continue
            if chunk:super().run(chunk,path);chunk=[]
            x=path[-1]
            if k=='export_trigger_value_to_variable':
                assert obj(v)['trigger']=='num_ships' and x.kind=='fleet'
                x.v[obj(v)['variable']]=x.size;self.exports+=1
            elif k=='clear_variable':
                x.v.pop(v,None)
            else:
                assert x.kind=='country'
                self.visits.append(x)
                for f in self.fleets[x]:
                    self.checked+=1
                    if self.test(obj(v)['limit'],path+[f]):self.run(v,path+[f])
        if chunk:super().run(chunk,path)
    def enter(self,p=None):
        self.context(p)
        self.run(actual[8],[self.actor])
        self.run(F['dtp_vsync'],[self.actor])
    def pick(self,k,p=None,forced=False):
        self.context(p);d=obj(B[n(k)])
        if not forced:assert self.test(d['potential'],[self.actor]) and self.test(d['allow'],[self.actor]),k
        self.run(d['effect'],[self.actor])
    def shows(self,k,p=None,enabled=False):
        self.context(p);d=obj(B[n(k)])
        return self.test(d['potential'],[self.actor]) and (not enabled or self.test(d['allow'],[self.actor]))
    def page(self,seat=1):
        return [self.targets[row(seat,j)]for j in range(1,9)if row(seat,j) in self.targets]
    def leave(self,p=None):
        self.context(p)
        self.actor.v['dtp_tab']=5
        self.run(F['dtp_vsync'],[self.actor])
def pages():
    for num in (0,1,7,8,9,16,17,121,1001):
        g=Fleets();a=g.populate(g.a,num);g.populate(g.b,9)
        junk=g.populate(g.a,5)
        for f,i in zip(junk,('dtp_marker','dtp_beacon','dtp_pick_tool')):f.flags.add(i)
        junk[3].size=0;junk[4].flags.discard('is_mobile')
        g.enter();assert g.p.v[n('n')]==num and g.shows('empty')==(num==0)
        read=g.page()
        assert not g.shows('prev',enabled=True)
        while g.shows('next',enabled=True):
            g.pick('next');read+=g.page()
            assert 0<len(g.page())<=8 and len(read)<=num
        assert read==a
        assert g.checked==(num+5)*max(1,(num+7)//8)
        assert not g.scans and not g.passes and set(g.visits)=={g.a}
        assert g.p.v[n('page')]==max(1,(num+7)//8)
        assert g.exports==num and not any(n('qty') in f.v for f in a)
        for i,f in enumerate(g.page(),1):assert g.p.v[n('ships'+str(i))]==f.size
        before=g.page();g.pick('next',forced=True);assert g.page()==before
        if num>8:g.pick('prev');assert g.page()==a[((num-1)//8-1)*8:((num-1)//8)*8]
        g.pick('other');assert not g.page() and not any(k.startswith(n(''))for k in g.targets)
        g.pick('open');assert g.page()==a[:8]
        g.leave();assert not any(k.startswith(n(''))for k in g.targets)
        assert not any(k.startswith(n('ships')) for k in g.p.v)
    g=Fleets();a=g.populate(g.a,9);g.enter();g.fleets[g.a]=a[:3]
    g.pick('next')
    assert g.page()==a[:3] and g.p.v[n('page')]==1
    a[0].links.pop('solar_system');a[2].flags.add('is_in_combat')
    g.pick('f1');assert g.page()==[a[0],a[2]] and g.shows('outside1') and g.shows('combat2')
    assert not g.shows('r1_1_sys') and g.shows('r1_2_sys')
    g.pick('r1_1');g.pick('f2');assert g.page()==[a[1]] and not g.shows('selected1')
    a[1].size=28;g.pick('refresh');assert g.p.v[n('ships1')]==28
    g.pick('f0');assert g.shows('selected1') and g.page()==a[:3]
    print('OK — 0/1/7/8/9/16/17/121/1001 mobile fleets, 8 rows, one owner traversal per normal page, shrinking roster, filters, counts and cleanup')

def safety():
    g=Fleets();a=g.populate(g.a,17);b=g.populate(g.b,4)
    g.enter();g.enter(g.a);g.pick('next')
    assert g.page()==a[8:16] and g.page(2)==b
    g.p.flags.add('dtp_arm_fl_del');g.a.flags.add('dtp_arm_fl_del')
    before=len(g.visits);g.pick('r1_4');g.pick('r1_4')
    assert len(g.visits)==before and g.targets[tf(1)] is a[11] and g.shows('selected4')
    assert 'dtp_arm_fl_del'not in g.p.flags and 'dtp_arm_fl_del'in g.a.flags
    assert g.targets[tc(1)] is g.a and g.targets['dtp_rcp_1'] is g.b
    g.pick('r2_3',g.a);assert g.targets[tf(2)] is b[2] and g.targets[tf(1)] is a[11]
    g.pick('r2_1',forced=True);assert g.targets[tf(1)] is a[11]
    a[8].links['owner']=g.b
    a[9].size=0
    del g.targets[row(1,3)]
    for j in (1,2,3):
        assert g.shows('lost'+str(j))
        g.pick('r1_'+str(j),forced=True);assert g.targets[tf(1)] is a[11]
    g.pick('lost1');assert g.page()==a[:8]
    g.targets[tc(1)]=g.b;assert g.shows('moved')
    g.pick('r1_1',forced=True);assert g.targets[tf(1)] is a[11]
    g.pick('refresh');assert g.page()==b
    assert not g.shows('selected4')
    g.p.flags.discard('dtp_host');assert not g.shows('r1_1')
    g.pick('r1_1',forced=True);g.pick('refresh',forced=True)
    assert g.targets[tf(1)] is a[11]
    g.leave();assert g.page(2)==b and g.targets[tf(2)] is b[2]
    g.p.flags.add('dtp_host');g.targets.pop(tc(1));g.enter()
    assert g.shows('none') and not g.shows('refresh',enabled=True) and tc(1) not in g.targets
    g.targets[tc(1)]=g.a;g.p.flags.add('dtp_v_blocked');g.enter()
    assert g.shows('noseat') and not g.page()
    g.targets[own(2)]=g.b;g.leave(g.a);assert g.page(2)==b
    g.context(g.a);g.run(parse('dtp_v_new_seat = { N = 2 }'),[g.a])
    assert not g.page(2) and own(2) not in g.targets and pin(2) not in g.targets
    print('OK — two operators, wrong seat, slot reuse, missing A, lost rights, changed A/owner, vanished fleets, duplicate presses, no rescan on pick')
def editor():
    for cancel in (False,True):
        g=Fleets();a=g.populate(g.a,3);p=g.p
        g.targets[tf(1)]=a[0]
        p.flags.discard('dtp_open');p.flags.update(['dtp_ed_open','dtp_u_clear'])
        p.v.update(dtp_edtab=14,dtp_edcat=3,dtp_edpg=5)
        g.context();assert g.test(option['trigger'],[p])
        g.run(option['hidden_effect'],[p])
        assert g.shows('returning') and 'dtp_u_clear' not in p.flags and 'dtp_ed_open' not in p.flags
        if not cancel:
            g.a.flags.add('dtp_ed_open');g.pick('r1_3')
            assert not g.grab and g.shows('busy') and 'dtp_ed_open'in g.a.flags
            g.a.flags.discard('dtp_ed_open')
        g.pick('return' if cancel else 'r1_2');g.pick('r1_3',forced=True)
        assert g.grab==['dtp.1995'] and g.targets[tf(1)] is a[0 if cancel else 1]
        assert 'dtp_ed_open'in p.flags and 'dtp_open'not in p.flags and not g.page()
        assert g.shows('head1own') and not g.shows('head') and not g.shows('head2own')
        del g.targets[tf(1)].links['owner'];assert g.shows('head1free') and not g.shows('head1own')
        del g.targets[tf(1)];assert g.shows('head') and not g.shows('head1free')
        assert [p.v[v]for v in ('dtp_edtab','dtp_edcat','dtp_edpg')]==[14,3,5]
    print('OK — builder round trips, preserve category, page and F, competing editor, no repeat launch')
def confirm():
    total=0
    for start,end in ((261,269),(262,270),(267,271)):
        for mode in ('same','cross','no_arm','seat','revoked','manual','owner','replace','lost','new_b','missing_b','mode','picked'):
            if start==262 and mode in ('new_b','missing_b'):continue
            if start==267 and mode in ('owner',):continue
            if start!=267 and mode=='mode':continue
            g=Fleets();a=g.populate(g.a,3);p=g.p;g.enter();g.pick('r1_1')
            if start==267:g.pick('other')
            def command(num):
                g.context();p.v.update(dtp_act=num,dtp_rr=-1)
                g.run(F['dtp_load'],[p])
                g.run(guard,[p])
                g.run(F['dtp_disarm'],[p])
                if num==start:g.run(actual[start],[p])
            if mode!='no_arm':
                command(start)
                assert n('pending') in p.flags and g.targets[n('actor1')] is p
            if mode=='cross':end2=269 if end!=269 else 270
            else:end2=end
            src=tc(1) if start==267 else tf(1)
            if mode=='seat':p.v['dtp_pidx']=2
            if mode=='revoked':p.flags.discard('dtp_host')
            if mode=='owner':a[0].links['owner']=g.b
            if mode=='replace':g.targets[src]=g.p if start==267 else a[1]
            if mode=='lost':del g.targets[src]
            if mode=='new_b':g.targets['dtp_rcp_1']=g.p
            if mode=='missing_b':del g.targets['dtp_rcp_1']
            if mode=='mode':p.flags.add(n('open'))
            if mode=='manual':g.run(F['dtp_set_tf'],[a[2]])
            if mode=='picked':
                if start==267:g.pick('open')
                g.pick('r1_1')
            command(end2)
            assert p.v['dtp_act']==(end if mode=='same' else -1),(start,mode,p.v)
            assert n('pending') not in p.flags and n('actor1') not in g.targets
            command(end2);assert p.v['dtp_act']==-1
            total+=1
    print('OK —',total,'dispatch checks before destructive payloads, changed targets, loss of rights, switched tab, retry and stale confirmations')

def layout():
    for m in (M,M.parent/'dtp_toolpack_uiod'):
        f=m/'interface/dtp_planet_editor.gui'
        if not f.exists():continue
        s=rd(f);g=Fleets();g.populate(g.a,9)
        group=single+batch+deco+['dqarljfg','dqdo0lrv']+['dtp_v41_'+k for k in batch[:3]]
        items=[x for x in controls(s) if x['name'].startswith(n('')) or x['name'] in group]
        assert len({x['name'] for x in items})==len(items)
        for d in items:
            assert d['x']>=-674 and d['x']+d['w']<=204
            assert d['y']>=(207 if compact else 232) and d['y']+d['h']<=(622 if compact else 715),d
            if 'alwaysTransparent' not in d and d['name'] not in deco+['dqdo0lrv']:assert d.get('tooltipText'),d
        def visible():
            shown=[d for d in items if g.test(obj(B[d['effect']])['potential'],[g.p])]
            active=[d for d in shown if 'alwaysTransparent' not in d and d['name'] not in deco+['dqdo0lrv']]
            for a,b in itertools.combinations(active,2):
                assert a['x']+a['w']<=b['x'] or b['x']+b['w']<=a['x'] or a['y']+a['h']<=b['y'] or b['y']+b['h']<=a['y'],(a,b)
            return {x['name']for x in shown}
        for p in range(1,17):
            g.p.v['dtp_pidx']=p;g.targets[tc(p)]=g.a;g.enter()
            for last in (False,True):
                if last:g.pick('next')
                g.pick('r%d_1'%p)
                shown=visible()
                assert sum(bool(re.fullmatch(r'dtp_nv_r\d+_\d+',k))for k in shown)==(1 if last else 8)
                assert shown>=set(single+['dqarljfg',n('selected1')]) and not set(batch)&shown
            g.p.flags.add(n('back'))
            assert 'dqarljfg' not in visible() and n('return') in visible()
            g.pick('other');shown=visible()
            assert set(batch+single+['dqarljfg'])<=shown and n('return') not in shown
            g.leave()
    ui=rd(M/'interface/dtp_editor_windows.gui')
    section=ui.split('name = "dtp_ed_win_14"')[1].split('name = "dtp_ed_win_15"')[0]
    y,h=map(int,re.search(r'name = "option_list".*?x = 14 y = (\d+).*?x = 194 y = (\d+)',section,re.S).groups())
    badges=[d for d in controls(section)if d['x']==18 and d['w']==190]
    assert badges and min(b['y'] for b in badges)>=y+h and max(b['y']+b['h'] for b in badges)<(693 if compact else 842)
    for lang,j in [('russian',0),('english',1),('simp_chinese',2)]:
        path,=list((M/'localisation'/lang).glob('*dtp_fleets*.yml'))
        assert path.read_bytes().startswith(b'\xef\xbb\xbf')
        keys=dict(re.findall('(?m)^ (\\w+):0 "(.*)"$',rd(path)))
        assert keys=={k:t[j] for k,t in locale().items()}
    print('OK — 16 seats, full and short pages, no intersecting clickable rows, editor legends, base and included UIOD layouts, 3 languages')
if __name__=='__main__':
    pages();safety();editor();confirm();layout()

