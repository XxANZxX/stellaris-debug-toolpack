#!/usr/bin/env python3
"""DTP 12.8.5. Run the generated worlds clauses in the existing offline model.
Models ownership, planet scopes and editor dispatch. Does not launch Stellaris."""
import collections,re,itertools
from test_orbit import M,rd,parse,obj,defs,B,T,F,actual,Session,controls,compact
from test_quick_marks import Entity
from planets85 import main_gui,quick,manual_labels,row,tc,tp,own,pin
F.update(defs(M/'common/scripted_effects/dtp_worlds.txt'))
for name in ['dtp_scripted_effects.txt','dtp_scripted_effects_03.txt']:
    for k,v in defs(M/'common/scripted_effects'/name).items():
        if k in ['dtp_set_tp','dtp_vsync','dtp_v_new_seat']:F[k]=v
options={}
for k,o,v in parse(rd(M/'events/dtp_events.txt')):
    if k=='country_event' and obj(v).get('custom_gui','').startswith('"dtp_pe_win_'):
        i=int(obj(v)['custom_gui'].split('_')[-1][:-1])
        options[i]=next(obj(d) for n,op,d in v if n=='option' and obj(d)['name']=='dtp_peopt_worlds')
assert sorted(options)==list(range(1,15))
class Worlds(Session):
    def __init__(self):
        super().__init__()
        self.colonies=collections.defaultdict(list);self.visits=[];self.checked=0
    def populate(self,who,n):
        result=[]
        for i in range(n):
            col=Entity('C'+str(i),'colony')
            planet=Entity('P'+str(i),'planet')
            planet.links.update(owner=who,colony=col,solar_system=self.space[i%len(self.space)])
            if not self.colonies[who]:
                planet.flags.add('capital');who.links['capital_scope']=col
            col.links.update(planet=planet,owner=who)
            self.colonies[who].append(col);result.append(planet)
        return result
    def pred(self,k,v,path):
        x=path[-1]
        if k=='planet':return self.test(v,path+[x.links[k]])
        if k=='is_colony':return ('colony' in x.links)==(v=='yes')
        if k=='is_owned_by':return x.links.get('owner') is self.scope(v,path)
        if k=='is_capital':return ('capital' in x.flags)==(v=='yes')
        if k=='any_country':return any(self.test(v,path+[u])for u in self.users)
        return super().pred(k,v,path)
    def run(self,nodes,path):
        chunk=[]
        for node in nodes:
            k,o,v=node
            if k not in ('every_owned_colony','planet'):
                chunk.append(node);continue
            if chunk:super().run(chunk,path);chunk=[]
            x=path[-1]
            if k=='planet':
                assert x.kind=='colony'
                self.run(v,path+[x.links[k]])
            else:
                assert x.kind=='country'
                self.visits.append(x)
                for col in self.colonies[x]:
                    self.checked+=1
                    if self.test(obj(v)['limit'],path+[col]):self.run(v,path+[col])
        if chunk:super().run(chunk,path)
    def enter(self,p=None):
        self.context(p)
        self.run(actual[7],[self.actor])
        self.run(F['dtp_vsync'],[self.actor])
    def pick(self,k,p=None,forced=False):
        self.context(p);d=obj(B['dtp_w_'+k])
        if not forced:assert self.test(d['potential'],[self.actor]) and self.test(d['allow'],[self.actor]),k
        self.run(d['effect'],[self.actor])
    def shows(self,k,p=None,enabled=False):
        self.context(p);d=obj(B['dtp_w_'+k])
        return self.test(d['potential'],[self.actor]) and (not enabled or self.test(d['allow'],[self.actor]))
    def page(self,seat=1):
        return [self.targets[row(seat,j)]for j in range(1,9)if row(seat,j) in self.targets]
    def leave(self,p=None):
        self.context(p)
        self.actor.v['dtp_tab']=6
        self.run(F['dtp_vsync'],[self.actor])
def pages():
    for n in (0,1,7,8,9,16,17,121,1001):
        g=Worlds();a=g.populate(g.a,n);g.populate(g.b,9)
        g.colonies[g.a].append(Entity('shipborne','colony'))
        g.enter();assert g.p.v['dtp_w_n']==n and g.shows('empty')==(n==0)
        if n:assert g.shows('capital1')
        read=g.page()
        assert not g.shows('prev',enabled=True)
        while g.shows('next',enabled=True):
            g.pick('next');read+=g.page()
            assert 0<len(g.page())<=8 and len(read)<=n
        assert read==a
        assert g.checked==(n+1)*max(1,(n+7)//8)
        assert not g.scans and not g.passes and set(g.visits)=={g.a}
        assert g.p.v['dtp_w_page']==max(1,(n+7)//8)
        before=g.page();g.pick('next',forced=True);assert g.page()==before
        if n>8:g.pick('prev');assert g.page()==a[((n-1)//8-1)*8:((n-1)//8)*8]
        g.pick('other');assert not g.page() and not any(k.startswith('dtp_w_')for k in g.targets)
        g.pick('open');assert g.page()==a[:8]
        g.leave();assert not any(k.startswith('dtp_w_')for k in g.targets)
    g=Worlds();a=g.populate(g.a,9);g.enter();g.colonies[g.a]=g.colonies[g.a][:3]
    g.pick('next')
    assert g.page()==a[:3] and g.p.v['dtp_w_page']==1
    g=Worlds();a=g.populate(g.a,11)
    g.colonies[g.a].append(g.colonies[g.a].pop(0));g.enter()
    assert g.page()==a[:8] and g.shows('capital1') and g.p.v['dtp_w_n']==11
    g.pick('next');assert g.page()==a[8:]
    g.a.links['capital_scope']=Entity('mobile capital','colony');g.pick('refresh')
    assert g.page()==a[1:9] and g.p.v['dtp_w_n']==11
    print('OK — capital appears once at top even if the game lists it last, mobile capital without planet skipped')
    print('OK — 0/1/7/8/9/16/17/121/1001 worlds, 8 rows, one owner traversal per page, bounded retry on disappearing last page, ship colonies excluded')
def safety():
    g=Worlds();a=g.populate(g.a,17);b=g.populate(g.b,4)
    g.enter();g.enter(g.a);g.pick('next')
    assert g.page()==a[8:16] and g.page(2)==b
    g.p.flags.add('dtp_arm_fl_del');g.a.flags.add('dtp_arm_fl_del')
    before=len(g.visits);g.pick('r1_4');g.pick('r1_4')
    assert len(g.visits)==before and g.targets[tp(1)] is a[11] and g.shows('chosen4')
    assert 'dtp_arm_fl_del'not in g.p.flags and 'dtp_arm_fl_del'in g.a.flags
    assert g.targets[tc(1)] is g.a and g.targets['dtp_rcp_1'] is g.b
    g.pick('r2_3',g.a);assert g.targets[tp(2)] is b[2] and g.targets[tp(1)] is a[11]
    g.pick('r2_1',forced=True);assert g.targets[tp(1)] is a[11]
    a[8].links['owner']=g.b
    a[9].links.pop('colony')
    del g.targets[row(1,3)]
    for j in (1,2,3):
        assert g.shows('lost'+str(j))
        g.pick('r1_'+str(j),forced=True)
    assert g.targets[tp(1)] is a[11]
    g.targets[tc(1)]=g.b;assert g.shows('moved')
    g.pick('r1_6',forced=True);assert g.targets[tp(1)] is a[11]
    g.pick('refresh');assert g.page()==b
    assert not g.shows('chosen4')
    g.p.flags.discard('dtp_host');assert g.shows('denied')
    g.pick('r1_1',forced=True);g.pick('refresh',forced=True)
    assert g.targets[tp(1)] is a[11]
    g.leave();assert g.page(2)==b and g.targets[tp(2)] is b[2]
    g.p.flags.add('dtp_host');g.targets.pop(tc(1));g.enter()
    assert g.shows('none') and not g.shows('refresh',enabled=True) and tc(1) not in g.targets
    g.targets[tc(1)]=g.a;g.p.flags.add('dtp_v_blocked');g.enter()
    assert g.shows('denied') and not g.page()
    g.targets[own(2)]=g.b;g.leave(g.a);assert g.page(2)==b
    g.context(g.a);g.run(parse('dtp_v_new_seat = { N = 2 }'),[g.a])
    assert not g.page(2) and own(2) not in g.targets and pin(2) not in g.targets
    print('OK — two operators, wrong seat, slot reuse, missing A, lost rights, changed A/owner, abandoned/destroyed worlds and duplicate presses')
def editor():
    for k,opt in options.items():
        g=Worlds();a=g.populate(g.a,3);p=g.p
        p.flags.discard('dtp_open');p.flags.update(['dtp_pe_open','dtp_u_clear'])
        p.v.update(dtp_petab=k,dtp_pecat=3,dtp_pepg=5)
        g.context();assert g.test(opt['trigger'],[p])
        g.run(opt['hidden_effect'],[p])
        assert g.shows('returning') and 'dtp_u_clear' not in p.flags and 'dtp_pe_open' not in p.flags
        if k==1:
            g.a.flags.add('dtp_pe_open');g.pick('r1_3')
            assert not g.grab and g.shows('busy') and 'dtp_pe_open'in g.a.flags
            g.a.flags.discard('dtp_pe_open')
        g.pick('r1_2');g.pick('r1_3',forced=True)
        assert g.grab==['dtp.1996'] and g.targets[tp(1)] is a[1] and g.targets['dtp_pv'] is a[1]
        assert 'dtp_pe_open'in p.flags and 'dtp_open'not in p.flags and not g.page()
        assert [p.v[v]for v in ('dtp_petab','dtp_pecat','dtp_pepg')]==[k,3,5]
    print('OK — 14 editor round trips, selection, cancel pending actions, competing editor, no repeat launch')
def layout():
    for m in (M,M.parent/'dtp_toolpack_uiod'):
        f=m/'interface/dtp_planet_editor.gui'
        if not f.exists():continue
        s=rd(f);g=Worlds();g.populate(g.a,9)
        items=[x for x in controls(s) if x['name'].startswith('dtp_w_') or x['name'] in quick+['dqnk8fcv']+manual_labels]
        assert len({x['name'] for x in items})==len(items)
        for d in items:
            assert d['x']>=-674 and d['x']+d['w']<=204
            assert d['y']>=(207 if compact else 232) and d['y']+d['h']<=(622 if compact else 715)
            if 'alwaysTransparent' not in d and d['name'] not in manual_labels:assert d.get('tooltipText'),d
        for p in range(1,17):
            g.p.v['dtp_pidx']=p;g.targets[tc(p)]=g.a;g.enter()
            for last in (False,True):
                if last:g.pick('next')
                g.pick('r%d_1'%p)
                shown=[d for d in items if g.test(obj(B[d['effect']])['potential'],[g.p])]
                active=[d for d in shown if 'alwaysTransparent' not in d]
                assert sum(bool(re.fullmatch(r'dtp_w_r\d+_\d+',d['name']))for d in active)==(1 if last else 8)
                for a,b in itertools.combinations(active,2):
                    assert a['x']+a['w']<=b['x'] or b['x']+b['w']<=a['x'] or a['y']+a['h']<=b['y'] or b['y']+b['h']<=a['y'],(a,b)
                assert {x['name']for x in shown}>=set(quick+['dqnk8fcv','dtp_w_chosen1'])
            g.leave()
    ui=rd(M/'interface/dtp_planet_windows.gui')
    for section in re.split(r'name = "dtp_pe_win_\d+"',ui)[1:]:
        y,h=map(int,re.search(r'name = "option_list".*?x = 14 y = (\d+).*?x = 194 y = (\d+)',section,re.S).groups())
        badges=[d for d in controls(section)if d['x']==18 and d['w']==190]
        assert len(badges)==2 and min(b['y'] for b in badges)>=y+h and max(b['y']+b['h'] for b in badges)<(693 if compact else 842)
    print('OK — 16 seats, full and short pages, no intersecting clickable rows, editor legends, base and included UIOD layouts')
if __name__=='__main__':
    pages();safety();editor();layout()

