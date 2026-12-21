#!/usr/bin/env python3
"""DTP 12.4.2. Offline regression against the shipped effect and trigger clauses.
Execute from the mod with python3 -B tools/test_review.py. No game or network required.
"""
import re,sys,collections
from pathlib import Path
from test_quick_marks import Model,M,rd,parse,obj,defs,B,T,F,country,body
from optimize import ser
def navigator():
    g=Model(312);h,a,b=g.users;s=g.space
    g.click('shortcut');g.targets.update(dtp_tc_1=a,dtp_rcp_1=h)
    g.hit('tab7_');assert g.slots()[1:]==s[::3][:9] and h.v['dtp_q_total']==104
    g.hit('fastnext_h')
    original=g.slots();assert original[1:]==s[::3][90:99]
    g.click('capa');assert g.slots()[0]==s[1] and h.v['dtp_q_filter']==1
    g.click('back');assert g.slots()==original and h.v['dtp_q_filter']==7 and h.v['dtp_q_skip']==90
    g.click('back');assert g.slots()[0]==s[1]
    g.click('capb');assert g.slots()[0]==s[0]
    g.hit('tab5_');g.click('near1');g.click('back')
    assert h.v['dtp_q_filter']==5 and g.slots()[0]==s[0]
    g.hit('fastnext_h');before=g.slots()
    g.click('near7');assert g.slots()[0]==s[96]
    g.click('back');assert g.slots()==before
    g.hit('tab3_');assert g.slots()[1:]==s[1::3][:9]
    g.targets['dtp_rcp_1']=b;g.hit('tab7_');assert g.state('empty7') and g.slots()[1:]==[None]*9
    g.click('capb');assert g.slots()[0] is s[2]
    g.click('back');assert g.state('empty7')
    b.links.pop('capital_scope')
    g.click('capb',active=False)
    g.click('capb',forced=True);assert g.state('empty7')
    g.click('shortcut',a);g.targets['dtp_rcp_2']=h;g.hit('tab7_',a)
    assert g.slots(a)[1:]==s[::3][:9] and g.state('empty7')
    g.click('capb',a);assert g.slots(a)[0]==s[0]
    g.click('back',a);assert g.slots(a)[1:]==s[::3][:9] and g.state('empty7')
    assert not g.marks()
    g=Model(50);h=g.player;h.links.pop('capital_scope')
    g.click('shortcut');g.hit('next_h');start=g.slots()
    g.click('near4');g.click('back');assert g.slots()==start and not g.slots()[0]
    g.click('back');assert g.slots()[0]==g.space[12]
    # The stale snapshot after two removals must not skip the next two marks.
    g=Model(152);s=g.space
    g.click('shortcut')
    for n in s:n.flags.add('dtp_marked')
    g.hit('tab6_');g.click('hot2');g.click('hot9')
    g.hit('fastnext_h');assert g.slots()[1:]==s[90:99]
    assert g.player.v['dtp_q_first']==89 and g.player.v['dtp_q_total']==150
    g.hit('undo_h');assert len(g.marks())==151
    print('OK — capital A/B, empty B, seven filters, same center, no capital, history, two admins, +10 after unmarking')
    # Distinct recipient B and page retained for all slots, with all controls active.
    g=Model(97);g.users.extend(country(str(i)) for i in range(13))
    for i,c in enumerate(g.users,1):
        c.flags.add('dtp_perm_planet')
        g.click('shortcut',c)
        g.targets['dtp_rcp_'+str(i)]=g.player if i%2 else g.assistant
        g.hit('tab7_',c);g.hit('next_h',c);g.click('capb',c)
    for i,c in enumerate(g.users,1):
        g.click('back',c)
        assert g.slots(c)[1:]==g.space[(i+1)%2::3][9:18] and c.v['dtp_q_skip']==9
    print('OK — independent B page history for 16 player slots')
    class Scan(Model):
        def __init__(self,n):
            super().__init__(n);self.scans=0;self.loads=0
        def run(self,nodes,path):
            self.scans+=sum(k=='every_system' for k,o,v in nodes)
            self.loads+=sum(k=='dtp_q_load_player' for k,o,v in nodes)
            return super().run(nodes,path)
    g=Scan(91);g.click('shortcut');g.click('hot1')
    scans=g.scans;loads=g.loads
    g.click('advanced')
    assert (scans,loads)==(g.scans,g.loads)
    g.click('full');g.targets.pop('dtp_ml_1')
    scans=g.scans;g.click('advanced');assert g.scans==scans+1
    g.click('full');g.globalflags.add('dtp_q_dirty');scans=g.scans
    g.click('advanced');assert g.scans==scans+1
    g.click('full');loads=g.loads;g.click('close');assert loads==g.loads
    g=Scan(46);s=g.space
    for sys0 in s:sys0.flags.add('dtp_marked')
    g.click('shortcut');g.hit('tab6_')
    for _ in range(5):g.hit('next_h')
    g.hit('remove_h');g.hit('range_h');assert g.slots()[1:]==s[36:45]
    for sys0 in s:sys0.flags.discard('dtp_marked')
    scans=g.scans;g.hit('range_h')
    assert g.scans==scans+1 and g.state('empty6') and g.player.v['dtp_q_skip']==0
    print('OK — last-page fallback, one pass for empty refresh, zero new scans on synchronized handoff, forced recovery if stale')
for folder,d in [('button_effects',B),('scripted_effects',F),('scripted_triggers',T)]:
    d.update(defs(M/'common'/folder/'dtp_collection.txt'))
for p in (M/'common/scripted_effects').glob('dtp_scripted_effects*.txt'):
    t=rd(p)
    for k in ('dyth6y12','dyszsbn5'):
        q=re.search(r'(?ms)^'+k+r' = \{.*?^\}',t)
        if q:F.update(obj(parse(q[0])))
for p in (M/'common/scripted_triggers').glob('dtp_scripted_triggers*.txt'):
    for k,b0 in re.findall(r'(?ms)^(\w+) = (\{.*?^\})',rd(p)):
        if k=='dwtiofn9' or 'has_specimen =' in b0 or 'dtp_edtab' in b0:T[k]=parse(b0)[0][2]
F.update(defs(M/'common/scripted_effects/dtp_shared85.txt'))
T.update(defs(M/'common/scripted_triggers/dtp_shared85.txt'))
ui=rd(M/'interface/dtp_editor_windows.gui').split('name = "dtp_ed_win_17"')[1].split('name = "dtp_ed_win_14"')[0]
def rect(line):return tuple(map(int,re.findall(r'[xy]=(-?\d+)',line)[:4]))
control={re.search('name="(\\w+)"',l)[1]:l for l in ui.splitlines() if 'effectbuttonType={' in l}
def overlap(a,b):
    x,y,w,h=a;u,v,d,e=b
    return min(x+w,u+d)>max(x,u) and min(y+h,v+e)>max(y,v)
trials={}
for f in (M/'common/button_effects').glob('dtp_buttons_*.txt'):
    for k,s in re.findall(r'(?ms)^(\w+) = (\{.*?^\})',rd(f)):
        if k not in control or not re.search(r'dtp_c_(relic|specimen|stage) = ',s):continue
        B[k]=parse(s)[0][2]
        ident=int(re.search(r' ID = (\d+)',s)[1])
        q=re.search(r' ITEM = (\w+)',s)
        tag=re.search(r'potential = \{\s+(\w+) = yes',s)[1]
        tv=ser(T[tag],True)
        cat=int(re.search(r'dtp_edcat value = (\d+)',tv)[1])
        n=re.search(r'dtp_edpg value = (\d+)',tv)
        kind=(1 if 'dtp_c_relic =' in s else 2) if q else int(re.search(r' K = (\d+)',s)[1])
        idx=int(re.search(r' CELL = (\d+)',s)[1])
        if q:
            assert rect(control['dtp_c_pick'+str(idx)])==rect(control[k])
            assert 'alwaysTransparent=yes' in control['dtp_c_pick'+str(idx)]
        trials[ident]=(k,cat,int(n[1]) if n else 1,kind,q[1] if q else '',idx)
assert len(trials)==339 and collections.Counter(d[3] for d in trials.values())=={1:68,2:261,3:2,4:2,5:3,6:3}
# Check routing to the original action, including the underlying item key.
routes={}
for f in (M/'events').glob('dtp_dispatch_*.txt'):
    t=rd(f)
    for q in re.finditer(r'(?ms)^\t{3}(?:else_)?if = \{\s+limit = \{\s+from = \{\s+check_variable = \{ which = dtp_act value = (\d+) \}\s+\}\s+\}\s+(event_target:dtp_t = \{.*?^\t{4}\})',t):
        if int(q[1]) in trials:routes[int(q[1])]=parse(q[2])
assert set(routes)==set(trials),sorted(set(trials)-set(routes))[:12]
class Collection(Model):
    def __init__(self,id,slot=1):
        super().__init__(11)
        k,cat,pg,kind,key,cell=trials[id]
        self.actor=self.root=self.player
        self.player.flags.update(['dtp_ed_open','dtp_ok_tc'])
        self.player.v.update(dtp_pidx=slot,dtp_edtab=17,dtp_edcat=cat,dtp_edpg=pg)
        self.tc='dtp_tc_'+str(slot)
        self.targets[self.tc]=self.targets['dtp_ev']=self.assistant
        self.owned=set();self.dlc=True;self.full=False;self.executed=[]
    def pred(self,k,v,path):
        if k in ('has_relic','has_specimen','can_give_specimen'):
            assert path[-1] is self.assistant
            return v in self.owned if k!='can_give_specimen' else not self.full
        if k=='host_has_dlc':return self.dlc
        return super().pred(k,v,path)
    def run(self,nodes,path):
        if not any(k in ('country_event','remove_relic','remove_specimen','add_relic','give_specimen') for k,o,v in nodes):
            return super().run(nodes,path)
        for k,op,v in nodes:
            if k=='country_event':
                assert path[-1] is self.player and obj(v)['id']=='dtp.29999'
                i=self.player.v['dtp_act'];self.executed.append(i)
                assert 'dtp_c_wait' not in self.player.flags
                self.local['dtp_t']=self.targets[self.tc];self.run(routes[i],[self.player])
            elif k in ('remove_relic','remove_specimen'):
                assert path[-1] is self.assistant
                self.owned.remove(v)
            elif k in ('add_relic','give_specimen'):
                assert path[-1] is self.assistant
                self.owned.add(v if k=='add_relic' else obj(v)['key'])
            else:super().run([(k,op,v)],path)
    def use(self,k,ok=True,force=False):
        d=obj(B[k]);p=[self.player]
        allow=self.test(d['potential'],p) and self.test(d['allow'],p)
        if not force:assert allow==ok,(k,allow,self.player.v)
        if force or allow:self.run(d['effect'],p)
def confirm():
    counts=collections.Counter()
    for i,(k,cat,pg,kind,key,idx) in trials.items():
        g=Collection(i,(i%16)+1)
        if key:
            g.use(k);assert g.executed==[i] and g.owned=={key}
            g.executed.clear()
        if kind in (4,6):g.owned=set(re.findall(r'remove_(?:specimen|relic) = (\w+)',ser(routes[i],True)))
        before=g.owned.copy()
        g.use(k)
        assert 'dtp_c_wait' in g.player.flags and not g.executed and g.owned==before
        assert g.player.v['dtp_c_cell']==idx
        g.use(k,False);g.use(k,force=True);assert not g.executed
        g.use('dtp_c_cancel');assert g.owned==before and not g.executed
        g.use(k)
        confirm='dtp_c_confirm'+str(kind)
        g.use(confirm);assert g.executed==[i],(k,i,kind,g.player.v)
        if kind in (1,2,4,6):assert not g.owned,(i,kind)
        else:assert g.owned,(i,kind)
        g.use(confirm,force=True);assert g.executed==[i]
        assert not any(t.startswith('dtp_c_owner_')for t in g.targets)
        counts[kind]+=1
    print('OK — 329 items and 10 bulk actions: stage, cancel, retry and confirm, clicks repeated before/after dispatch')
    for kind in range(1,7):
        i=next(i for i,d in trials.items() if d[3]==kind and d[1]!=1)
        k,cat,pg,kind,key,idx=trials[i]
        for case in range(12):
            g=Collection(i);p=g.player
            if key:g.owned.add(key)
            g.use(k)
            if case==0:p.flags.discard('dtp_host')
            if case==1:g.targets[g.tc]=g.guest
            if case==2:g.targets[g.tc]=g.targets['dtp_ev']=g.guest
            if case==3:g.targets.pop('dtp_ev')
            if case==4:p.v['dtp_edpg']+=1
            if case==5:p.v['dtp_edcat']+=1
            if case==6:p.flags.discard('dtp_ed_open')
            if case==7:g.dlc=False
            if case==8:g.run(F['dtp_disarm'],[p])
            if case==11:g.run(F['dyszsbn5'],[p])
            if case==9:p.v['dtp_c_id']=0
            if case==10:
                if key:g.owned.clear()
                else:p.v['dtp_c_kind']=0
            g.use('dtp_c_confirm'+str(kind),force=True);assert not g.executed,(case,k)
        if kind==2:
            g=Collection(i);g.full=True;g.use(k,False);g.use(k,force=True)
            assert not g.executed
            g.owned.add(key);g.use(k);g.use('dtp_c_confirm2');assert not g.owned
        a,b,c=[rect(control['dtp_c_'+n]) for n in ['note'+str(kind),'confirm'+str(kind),'cancel']]
        assert not (overlap(a,b) or overlap(a,c) or overlap(b,c))
        assert not any(overlap(b,rect(control[q])) or overlap(c,rect(control[q])) for q,_,_,_,_,_ in trials.values())
    print('OK — 72 stale or invalid confirmations refused, full exhibit, click areas')
if __name__=='__main__':navigator();confirm()

