#!/usr/bin/env python3
"""DTP 12.5.0. Simulated slot reuse, system transfers, hyperlane edits and monthly work.
Run python3 -B tools/test_stability.py. Native Stellaris effects are modeled."""
from test_recipients import *
from test_quick_marks import Model,country,Entity
from test_groups import go
def seats():
    g=Room()
    g.a.v['dtp_pidx']=3
    g.targets['dtp_tc_2']=g.b;g.targets['dtp_q_2_1']=g.space[1];g.users[5].flags.add('dtp_v_bank1_2')
    g.context(g.b);g.run(F['dxxohrp'],[g.b])
    assert g.b.v['dtp_pidx']==2 and 'dtp_tc_2'not in g.targets and 'dtp_q_2_1'not in g.targets and 'dtp_v_bank1_2'not in g.users[5].flags
    for i,c in enumerate(g.users[3:16],4):c.v['dtp_pidx']=i
    g.targets['dtp_tc_16']=g.a;g.targets['dtp_q_16_0']=g.space[1]
    c=g.users[16];c.v['dtp_pidx']=16;c.flags.add('dtp_open')
    g.context(c);g.run(F['dxxohrp'],[c])
    assert c.v['dtp_pidx']==0 and 'dtp_v_blocked'in c.flags and 'dtp_open'not in c.flags
    assert g.targets['dtp_tc_16']is g.a and g.targets['dtp_q_16_0']is g.space[1]
    g.users.remove(g.users[9]);g.run(F['dxxohrp'],[c]);assert c.v['dtp_pidx']==10
    assert 'dtp_v_registered'in c.flags and 'dtp_v_blocked'not in c.flags
    n=g.passes;g.run(F['dxxohrp'],[c]);assert g.passes==n
    print('OK — missing slot 2, duplicate slot 16, no overwrite on overflow, retry fills slot 10, cached seat')
def event(f,n):
    return next(obj(e)['immediate'] for k,o,e in parse(rd(M/'events'/f)) if k in ('event','country_event')and obj(e)['id']==n)
dispatch=event('dtp_dispatch_01.txt','dtp.30000')
class Map(Room):
    def __init__(self):
        super().__init__();self.tab(1)
        self.p.flags.add('dtp_u_counted');self.p.v['dtp_mcount']=2
        self.targets.update(dtp_ml_1=self.space[1],dtp_ml_2=self.space[4])
        self.space[1].flags.add('dtp_marked');self.space[4].flags.add('dtp_marked')
        self.ops=[];self.refuse=False;self.edits=[];self.fleets=0
    def pred(self,k,v,path):
        if k=='has_hyperlane_to':return self.scope(v,path) in path[-1].neighbors
        if k=='any_owned_fleet':return False
        if k=='has_fleet_flag':return v in path[-1].flags
        return super().pred(k,v,path)
    def run(self,nodes,path):
        # Substitute only engine primitives. All UI checks, scope and
        # routing are evaluated from the generated scripts.
        if len(nodes)>1:
            special={'add_hyperlane','remove_hyperlane','every_owned_fleet','delete_fleet','every_owned_ship','dtp_sp_load'}
            if any(k in special or (k=='every_system' and self.p.v.get('dtp_act') in (75,77,89)) or (k=='fleet_event'and obj(v)['id']=='dtp.1281')for k,o,v in nodes):
                carry=[]
                for k,o,v in nodes:
                    if k in special or k in ('every_system','fleet_event'):
                        if carry:super().run(carry,path);carry=[]
                        self.run([(k,o,v)],path)
                    else:carry.append((k,o,v))
                if carry:super().run(carry,path)
                return
        if len(nodes)==1:
            k,o,v=nodes[0];x=path[-1]
            if k in ('add_hyperlane','remove_hyperlane'):
                a,b=(self.scope(obj(v)[n],path)for n in ('from','to'))
                if not self.refuse:
                    for z,t in [(a,b),(b,a)]:
                        if k=='add_hyperlane':z.neighbors.append(t)
                        else:z.neighbors.remove(t)
                    self.edits.append((k,a,b))
                return
            if k=='dtp_sp_load':return
            if k=='every_system' and self.p.v.get('dtp_act') in (75,77,89):
                self.ops.extend((self.p.v['dtp_act'],z,self.local.get('dtp_r'))for z in self.space if self.test(obj(v)['limit'],path+[z]))
                return
            if k=='every_owned_fleet':
                self.fleets+=1
                for z in x.links.get('fleets',[]):
                    if self.test(obj(v)['limit'],path+[z]):self.run(v,path+[z])
                return
            if k=='delete_fleet':x.flags.add('deleted');return
            if k=='fleet_event':assert obj(v)['id']=='dtp.1281';x.flags.add('renewed');return
            if k=='every_owned_ship':x.flags.add('ships');return
        super().run(nodes,path)
    def issue(self,n):
        self.context();self.p.v.update(dtp_act=n,dtp_dis=1);self.run(dispatch,[self.p])
def pair():
    g=Map();go(g,'go_link',force=True);assert not g.edits
    go(g,'link');go(g,'lane_cancel');assert not g.edits
    go(g,'link');go(g,'go_link');assert len(g.edits)==1 and shown(g,'dtp_v_cut')
    go(g,'go_link',force=True);assert len(g.edits)==1
    go(g,'cut');go(g,'go_cut');assert len(g.edits)==2 and shown(g,'dtp_v_link')
    assert all('dtp_marked'in g.space[j].flags for j in (1,4))
    for j in range(7):
        g=Map();go(g,'link')
        if j==0:g.targets['dtp_ml_2']=g.space[7];g.space[7].flags.add('dtp_marked')
        if j==1:g.p.flags.remove('dtp_host')
        if j==2:g.globalflags.add('dtp_q_dirty')
        if j==3:g.p.v['dtp_mcount']=3
        if j==4:g.targets['dtp_v_lock']=g.a
        if j==5:g.refuse=True
        if j==6:g.space[1].flags.clear()
        go(g,'go_link',force=True);assert not g.edits and g.p.v['dtp_rr']==2
    print('OK — connect, disconnect, cancel, repeated confirm, changed endpoint, changed host, denied permission and simulated engine refusal')
def transfer():
    for stage,apply in [(73,75),(74,77),(88,89)]:
        g=Map();g.issue(apply);assert not g.ops
        g.issue(stage);assert not g.ops
        g.issue(apply);assert len(g.ops)==2 and all(x[0]==apply and x[2] is g.b for x in g.ops)
        if apply==75:assert g.targets['dtp_log1_tgt'] is g.b
        else:assert 'dtp_log1_tgt' not in g.targets
        g.issue(apply);assert len(g.ops)==2
        for j in range(3):
            g=Map();g.issue(stage)
            if j==0:g.globalflags.add('dtp_q_dirty')
            if j==1:g.space[1].flags.clear()
            if j==2:g.p.flags.remove('dtp_host')
            g.issue(apply);assert not g.ops
    g=Map();g.issue(73);g.targets['dtp_rcp_1']=g.a;g.issue(75);assert not g.ops
    g=Map();g.issue(73);g.targets['dtp_v_signer']=g.a;g.issue(75);assert not g.ops
    print('OK — three destructive system actions require matching confirmation, clean marks, permission and stable B')
def fleets():
    g=Map()
    month=event('dtp_catalog_events.txt','dtp.1207')
    batch=next(v for k,o,v in month if k=='every_country'and 'dtp_beacon'in str(v))
    assert len([1 for k,o,v in month if k=='every_country'and 'every_owned_fleet'in str(v)])==1
    assets=[Entity('f'+str(i),'fleet')for i in range(6)]
    for obj0,flags in zip(assets,['dtp_beacon','dtp_marker','dtp_marker dtp_mk_alive','','dtp_beacon dtp_marker','dtp_marker']):
        obj0.flags.update(flags.split())
    g.p.links['fleets']=assets[:5];g.users[3].links['fleets']=assets[5:]
    g.p.flags.remove('dtp_open');g.run([('every_country','=',batch)],[g.p])
    assert g.fleets==3 and [i for i,f in enumerate(assets)if 'deleted'in f.flags]==[0,4]
    assert [i for i,f in enumerate(assets)if 'renewed'in f.flags or 'ships'in f.flags]==[1]
    print('OK — 1 fleet traversal per player, live / expired / unrelated / beacon / AI fleet cases')
def layouts():
    for path in (M,M.parent/'dtp_toolpack_uiod'):
        f=path/'interface/dtp_planet_editor.gui'
        if not f.exists():continue
        chunk=rd(f).split('name = "dtp_root"')[1].split('name = "dtp_marks_grip"')[0]
        ui=[d for d in controls(chunk) if d['w']>1 and d['x']>=-680 and 'tooltipText'in d and 'alwaysTransparent'not in d]
        g=Map()
        for k in ['','link','go_link','cut','go_cut']:
            if k:go(g,k)
            state=[d for d in ui if visible(g,d)]
            check_overlap(state)
            assert any(d['name'].startswith('dtp_v_')for d in state)
    for k,n in [('editor',17),('planet',14)]:
        gui=rd(M/'interface'/('dtp_'+k+'_windows.gui'))
        assert gui.count('name = "dtp_v_guide"')==n
    print('OK — pair toolbar hit areas and guide strips in all 31 editors')
if __name__=='__main__':seats();pair();transfer();fleets();layouts()
