#!/usr/bin/env python3
"""Offline regression harness for DTP 12.3. Reads the actual generated clauses.
Native stock, membership and graphics are modeled, not a Stellaris runtime.
Usage: python3 -B tools/test_workshop.py [path-to-dtp_toolpack]
"""
from pathlib import Path
import sys,re,collections,copy
base=Path(sys.argv[1]) if len(sys.argv)>1 else (Path(__file__).resolve().parents[1]/'dtp_toolpack')
sys.path.insert(0,str(Path(__file__).resolve().parent))
from test_quick_marks import Model,Entity,country,rd,obj,parse,defs,body,F,T,B,M
from optimize import ser
for k,d in [('scripted_effects',F),('scripted_triggers',T),('button_effects',B)]:
    d.update(defs(M/'common'/k/'dtp_workshop.txt'))
for k,d,keys in [('scripted_effects',F,'dtp_set_tc dtp_set_rcp dtp_load dtp_clist dxdo31j dtp_log'),
                 ('scripted_triggers',T,'dxcyym2 dx0wny0 dtp_is_host')]:
    p=defs(M/'common'/k/('dtp_'+k+'.txt'))
    for name in keys.split():d[name]=p[name]
for folder,db in [('scripted_effects',F),('scripted_triggers',T),('button_effects',B)]:
    db.update(defs(M/'common'/folder/'dtp_recipients.txt'))
    db.update(defs(M/'common'/folder/'dtp_groups.txt'))
    db.update(defs(M/'common'/folder/'dtp_gifts.txt'))
for f in (M/'common/scripted_triggers').glob('dtp_scripted_triggers*.txt'):
    q=re.search(r'(?ms)^dzt8ky0d = \{.*?^\}',rd(f))
    if q:T.update(obj(parse(q[0])))
events={obj(ev)['id']:obj(ev) for k,o,ev in parse(rd(M/'events/dtp_workshop.txt')) if k=='country_event'}
actual={}
for fn in ['dtp_dispatch_01.txt','dtp_dispatch_02.txt']:
    for k,o,ev in parse(rd(M/'events'/fn)):
        if k!='country_event':continue
        for cond,op,v in obj(ev)['immediate']:
            if cond not in ('if','else_if'):continue
            s=ser(v[:1],True)
            match=re.fullmatch(r'limit = \{ from = \{ check_variable = \{ which = dtp_act value = (\d+) \} \} \}',s)
            if match:actual[int(match[1])]=v[1:]
            if 'dtp_act value >= 135' in s:actual[135]=v[1:]
            if 'dtp_rr value > -1' in s:tail=[(cond,op,v)]
def exists(c):return c is not None
class Run(Model):
    def __init__(self):
        super().__init__(40)
        self.globalflags.add('dtp_host_set')
        self.p=self.player
        self.a=self.assistant;self.b=self.guest
        self.player.flags.add('dtp_open')
        self.p.v.update(dtp_pidx=1,dtp_tab=3,dtp_res=1,dtp_amount=100,dtp_years=5,dtp_cpage=0)
        self.a.v.update(dtp_pidx=2,dtp_tab=2,dtp_cpage=0)
        self.a.flags.add('dtp_open')
        self.targets.update(dtp_tc_1=self.a,dtp_rcp_1=self.b,dtp_tc_2=self.b,dtp_rcp_2=self.p)
        self.users.extend(country('AI%d'%i) for i in range(21))
        self.ais=set(self.users[3:])
        self.stock=collections.defaultdict(float)
        self.creates=True;self.block=False;self.called=[];self.scans=0;self.rewards=[];self.passes=0
    def pred(self,k,v,path):
        x=path[-1]
        if k=='is_subject':return bool(x.links.get('overlord'))==(v=='yes')
        if k=='overlord':return 'overlord'in x.links and self.test(v,path+[x.links['overlord']])
        if k=='is_ai':return (x in self.ais)==(v=='yes')
        if k=='is_country_type':return v=='default'
        if k=='has_federation':return exists(x.links.get('federation'))==(v=='yes')
        if k=='is_in_federation_with':
            y=self.scope(v,path)
            return bool(x.links.get('federation')) and x.links['federation']==y.links.get('federation')
        return super().pred(k,v,path)
    def val(self,v,path):
        if not v.lstrip('-').isdigit() and '.' not in v and v not in path[-1].v:return 0
        return super().val(v,path)
    def run(self,nodes,path):
        x=path[-1];when=None
        for k,op,vl in nodes:
            if k=='if':when=False
            if k in ('if','else_if','else'):
                assert when is not None
                if not when and (k=='else' or self.test(obj(vl)['limit'],path)):
                    self.run(vl,path);when=True
                continue
            when=None
            if k in ('dtp_ffill_a','dtp_ffill_b'):continue  # no ship designs in this model
            if k=='every_country':
                self.passes+=1
                ids=[a for a,o,b in vl if a and a.startswith('dtp_v_reward_')]
                if ids:self.called.append([234,233,363,364,368,370][int(ids[0][-1])-1])
            if k and k.startswith('dtp_v_reward_'):
                self.rewards.append((k,x));continue  # game-only payload boundary
            if k=='export_resource_stockpile_to_variable':
                d=obj(vl);x.v[d['variable']]=self.stock[(x,d['resource'])]
            elif k=='add_resource':
                d=obj(vl);res=next(a for a in d if a!='mult')
                self.stock[(x,res)]=max(0,min(1000,self.stock[(x,res)]+int(d[res])*x.v[d['mult']]))
            elif k=='join_alliance':
                if self.block:continue
                y=self.scope(obj(vl)['who'],path)
                assert not x.links.get('federation')
                if not y.links.get('federation') and not self.creates:continue
                self.union(y,x)
            elif k=='remove_from_federation':
                if not self.block:x.links.pop('federation')
            elif k=='dissolve_federation':
                if self.block:continue
                for c in self.users:
                    if c.links.get('federation')==x:c.links.pop('federation')
            elif k=='country_event':
                i=obj(vl)['id']
                if i=='dtp.29999':
                    self.called.append(x.v['dtp_act']);continue
                if i=='dtp.15':self.called.append(15);continue
                if i in events:
                    state=(self.actor,self.root,self.local)
                    self.actor=self.root;self.root=x;self.local={}
                    ev=events[i]
                    if self.test(ev['trigger'],[x]):self.run(ev['immediate'],[x])
                    self.actor,self.root,self.local=state
                else:super().run([(k,op,vl)],path)
            else:
                if k=='every_system':self.scans+=1
                super().run([(k,op,vl)],path)
    def union(self,*people):
        x=people[0].links.get('federation') or Entity('Union','federation')
        for c in people:c.links['federation']=x
        return x
    def context(self,p=None):
        self.actor=self.root=p or self.p;self.local={}
    def tab(self,n):self.p.v['dtp_tab']=n
    def enabled(self,name):
        self.context();d=obj(B['dtp_u_'+name])
        return self.test(d['potential'],[self.actor]) and self.test(d['allow'],[self.actor])
    def hitnew(self,name,forced=False,p=None):
        self.context(p)
        d=obj(B['dtp_u_'+name])
        if not forced:
            assert self.test(d['potential'],[self.actor]),(name,'hidden')
            assert self.test(d['allow'],[self.actor]),(name,'disabled')
        self.run(d['effect'],[self.actor])
    def dispatch(self,i,p=None):
        self.context(p)
        c=self.actor
        c.v['dtp_rr']=-1
        self.run(F['dtp_load'],[c]);self.run(F['dtp_disarm'],[c])
        self.run(actual[i],[c]);self.run(tail,[c])
    @property
    def result(self):return self.p.v['dtp_last_ok']
def resources():
    g=Run();h,a,b=g.p,g.a,g.b
    g.stock[a,'energy']=970
    g.dispatch(132)
    assert g.stock[a,'energy']==1000 and h.v['dtp_u_after']==1000 and h.v['dtp_u_before']==970
    g.hitnew('undo');assert g.result==1 and g.stock[a,'energy']==970
    g.hitnew('undo',True);assert g.stock[a,'energy']==970 and g.result==2
    g.stock[a,'energy']=12.25;g.dispatch(133);assert g.stock[a,'energy']==0
    g.targets['dtp_tc_1']=b;assert not g.enabled('undo');g.hitnew('undo',True);assert g.result==2 and g.stock[b,'energy']==0
    g.targets['dtp_tc_1']=a;g.hitnew('undo');assert g.stock[a,'energy']==12.25
    g.dispatch(134);assert g.stock[a,'energy']==100
    g.stock[a,'energy']=88;g.hitnew('undo');assert g.stock[a,'energy']==88 and g.result==2
    g.dispatch(134);g.hitnew('undo');assert g.stock[a,'energy']==88
    h.v.update(dtp_amount=43,dtp_res=7)
    g.dispatch(135);assert (h.v['dtp_res'],h.v['dtp_amount'])==(7,43) and g.stock[a,'energy']==100
    h.v.update(dtp_amount=32,dtp_res=8);g.dispatch(132)
    assert 'dtp_u_saved' not in h.flags and g.stock[a,'physics_research']==32
    g.dispatch(133);assert g.result==2 and g.stock[a,'physics_research']==32
    h.flags.discard('dtp_host');h.v.update(dtp_res=1,dtp_amount=920)
    g.dispatch(134);assert g.result==0 and g.stock[a,'energy']==100
    h.flags.add('dtp_perm_res')
    for j in range(1,20):
        h.v.update(dtp_res=j,dtp_amount=57);g.dispatch(132)
        assert g.result==1
        if j not in (8,9,10):g.hitnew('undo');assert g.result==1
    assert g.stock[a,'energy']==100
    g.tab(4);g.hitnew('term3');g.hitnew('power0')
    assert h.v['dtp_val']==-25 and h.v['dtp_years']==0
    for j in range(1,9):
        assert g.targets['dtp_log%d_actor'%j]==h and h.v['dtp_logcode_%d'%j]>0
    del g.targets['dtp_log4_actor'];g.dispatch(132)
    assert 'dtp_log5_actor' not in g.targets and g.targets['dtp_log8_actor']==h
    print('OK — 19 resources, cap, fractional balance, repeat, set, undo guard, research, permissions, modifier presets and log gaps')
def diplo():
    g=Run();h,a,b=g.p,g.a,g.b;g.tab(7)
    g.hitnew('f0');assert not a.links.get('federation')
    g.hitnew('fcancel');g.hitnew('fok0',True);assert g.result==2 and not a.links.get('federation')
    g.creates=False;g.hitnew('f0');g.hitnew('fok0')
    assert g.result==2 and not a.links.get('federation')
    g.creates=True;g.hitnew('f0');g.hitnew('fok0')
    assert g.result==1 and a.links['federation']==b.links['federation']
    g.hitnew('f4');g.hitnew('fok4');assert 'federation' not in b.links
    g.hitnew('f1');g.hitnew('fok1');assert a.links['federation']==b.links['federation']
    g.hitnew('f3');g.hitnew('fok3');assert 'federation' not in a.links
    g.hitnew('f2');g.hitnew('fok2');assert a.links['federation']==b.links['federation']
    g.hitnew('f5');g.targets['dtp_tc_1']=b;g.hitnew('fok5',True)
    assert g.result==2 and 'federation' in b.links
    g.targets['dtp_tc_1']=a;g.hitnew('f5');a.links.pop('federation');g.union(a);g.hitnew('fok5')
    assert g.result==2 and 'federation' in a.links
    assert not g.enabled('f4');g.hitnew('f4',True);assert g.result==2 and 'dtp_u_fed' not in h.flags
    g.hitnew('f5');h.flags.remove('dtp_host');g.hitnew('fok5',True)
    assert 'federation' in a.links and g.result!=1
    h.flags.add('dtp_perm_diplo');g.hitnew('f5');g.hitnew('fok5');assert 'federation' not in a.links
    g.hitnew('dswap');assert g.targets['dtp_tc_1']==b and g.targets['dtp_rcp_1']==a
    g.targets['dtp_tc_1']=a;assert not g.enabled('f0');g.hitnew('f0',True);assert 'dtp_u_fed' not in h.flags
    print('OK — 6 federation paths in simulation, refusal by engine, cancel, same A/B, changed union or player, lost rights')
def selection():
    g=Run();h,a,b=g.p,g.a,g.b;g.tab(2)
    g.dispatch(3);assert g.targets['dtp_cl_1']==h and h.v['dtp_cn']==24
    g.dispatch(112);assert h.v['dtp_u_page']==2 and g.targets['dtp_cl_1']==g.users[10]
    g.dispatch(90);assert g.targets['dtp_tc_1']==g.users[10]
    g.hitnew('filter1_0',p=a);assert a.v['dtp_cn']==3 and g.targets['dtp_u_reader']==a
    g.dispatch(90);assert g.result==2 and g.targets['dtp_tc_1']==g.users[10]
    g.hitnew('stale');assert g.targets['dtp_cl_1']==g.users[10]
    g.hitnew('filter2_0');assert h.v['dtp_cn']==21
    g.union(a,b);g.hitnew('filter3_0');assert h.v['dtp_cn']==2
    g.dispatch(90);g.dispatch(93);assert g.targets['dtp_tc_1']==a and g.targets['dtp_rcp_1']==b
    g.hitnew('swap');assert g.targets['dtp_tc_1']==b and g.targets['dtp_rcp_1']==a
    g.dispatch(501);assert g.called==[15] and g.targets['dtp_u_recipient']==b
    g.targets['dtp_tc_1']=h;g.dispatch(501);assert g.called==[15] and g.result==2
    g.targets['dtp_tc_1']=g.users[4];g.dispatch(484);assert g.result==2
    g.targets['dtp_tc_1']=b;g.dispatch(484);assert 'dtp_perm_res' in b.flags
    h.flags.remove('dtp_host');g.dispatch(483);g.dispatch(501);assert g.called==[15] and 'dtp_perm_res' in b.flags
    print('OK — filtering and paging, shared list invalidation, A/B swap, AI and host checks, recipient guard')
def mass():
    g=Run();p=g.player
    for j,(tab,num) in enumerate([(1,72),(16,379),(3,234),(3,233)]):
        g.tab(tab)
        def command(z):
            g.context();p.v['dtp_u_cmd']=z
            g.run(events['dtpu.2']['immediate'],[p])
        n=len(g.called);command(90+j);command(80+j)
        assert len(g.called)==n
        command(90+j);assert len(g.called)==n+1 and g.called[-1]==num
        command(90+j);assert len(g.called)==n+1
        if j>=2:
            command(80+j);p.v['dtp_amount']+=1;command(90+j);assert len(g.called)==n+1
    g.tab(15);g.hitnew('home_marks');assert 'dtp_q_open' in p.flags
    g.click('shortcut');n=g.scans;g.click('shortcut')
    assert g.scans==n
    print('OK — two-click dispatch, changed amount, marks shortcut and cached reopen')
if __name__=='__main__':
    resources();diplo();selection();mass()

