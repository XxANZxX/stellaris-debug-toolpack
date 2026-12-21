#!/usr/bin/env python3
"""DTP 12.4.3. Offline tests for the generated recipient panels and routing.
Run python3 -B tools/test_recipients.py from the mod. This models button events
through the actual per-empire reward loop. The game and network are not emulated.
"""
from test_orbit import M,rd,Session,B,F,T,main,parts,obj,parse,visible,check_overlap,controls
import re
for k,s in parts(rd(M/'common/scripted_effects/dtp_scripted_effects_03.txt')):
    if k=='dtp_vsync':F[k]=parse(s[1:-1])
OPS=['dqruayy8','dq1l0w03','dqnolw5a','dqntpa07','dqjxmfbw','dqhsf0px']
OK=['dtp_u_mass2','dtp_u_mass3']+['dtp_b_ok'+str(i) for i in range(3,7)]
ACT=[234,233,363,364,368,370]
class Room(Session):
    def pred(self,k,v,path):
        if k=='is_country_type':return v==path[-1].links.get('type','default')
        if k=='is_same_species':return True
        if k=='has_modifier':return False
        return super().pred(k,v,path)
def shown(g,k,p=None):
    g.context(p);return g.test(obj(B[k])['potential'],[g.actor])
def enabled(g,k,p=None):
    return shown(g,k,p) and g.test(obj(B[k])['allow'],[g.actor])
def click(g,k,p=None,force=False):
    if not force:assert enabled(g,k,p),(k,g.actor,g.actor.v)
    g.context(p);g.run(obj(B[k])['effect'],[g.actor])
def panel(g,j=0):
    g.tab(3 if j<2 else 16)
    g.p.v['dtp_gmpage']=2
    click(g,OPS[j])
    assert g.p.v['dtp_tab']==18 and g.targets['dtp_b_reader'] is g.p
def rows(g):
    return [g.targets['dtp_b_row_'+str(i)] for i in range(1,11) if shown(g,'dtp_b_row'+str(i))]
def cleared(g):
    assert not any(k.startswith('dtp_b_')for k in g.targets)
    assert all('dtp_b_member' not in p.flags for p in g.users)
    assert 'dtp_b_wait' not in g.p.flags
def test_grants():
    dispatch=rd(M/'events/dtp_workshop.txt')
    for i,op in enumerate(OPS):
        reg=r'every_country = \{\s*limit = \{ has_country_flag = dtp_b_member dtp_b_eligible = yes \}\s*dtp_v_reward_'+str(i+1)+r' = yes\s*\}'
        assert len(re.findall(reg,dispatch))==1 and ('dtp_v_reward_'+str(i+1)) in F
        g=Room();p=g.p;confirm=OK[i];panel(g,i)
        assert not g.called and rows(g)==[p,g.a,g.b]
        assert [k for k in OK if enabled(g,k)]==[confirm]
        assert p.v['dtp_b_total']==3 and shown(g,'dtp_b_you1') and shown(g,'dtp_b_aa2') and shown(g,'dtp_b_bb3')
        assert shown(g,'dtp_b_purpose'+str(i+1))
        assert not enabled(g,'dtp_b_prev') and not enabled(g,'dtp_b_next')
        click(g,'dtp_b_cancel');assert not g.called and p.v['dtp_tab']==(3 if i<2 else 16)
        cleared(g);panel(g,i);click(g,confirm);click(g,confirm,force=True)
        assert [x for _,x in g.rewards]==[p,g.a,g.b]
        assert g.called==[ACT[i]] and p.v['dtp_tab']==(3 if i<2 else 16)
        cleared(g)
        g=Room();panel(g,i);click(g,OK[(i+1)%6],force=True);assert not g.called
        g=Room();panel(g,i);g.p.flags.discard('dtp_host')
        assert not enabled(g,confirm);click(g,confirm,force=True);assert not g.called
    for res in range(1,20):
        for i in range(2):
            g=Room();g.p.v.update(dtp_res=res,dtp_years=0,dtp_amount=100000)
            panel(g,i)
            assert [j for j in range(1,20) if shown(g,'dtp_b_res'+str(j))]==[res]
            assert g.p.v['dtp_u_n']==100000 and g.p.v['dtp_u_y']==0 and g.p.v['dtp_u_r']==res
            click(g,OK[i]);assert g.called==[ACT[i]]
    for n in ('dtp_amount','dtp_years','dtp_res'):
        g=Room();panel(g,1);g.p.v[n]+=1
        assert not enabled(g,OK[1]);click(g,OK[1],force=True);assert not g.called
    print('OK — six preview / cancel / confirm routes, rights, changed parameters, repeated clicks, 19 resources')
def test_pages():
    for size in (1,3,9,10,11,20,21,24):
        g=Room();g.ais=set(g.users[size:]);panel(g);allrows=rows(g)
        assert not enabled(g,'dtp_b_prev')
        while enabled(g,'dtp_b_next'):
            click(g,'dtp_b_next');assert enabled(g,'dtp_b_prev');allrows+=rows(g)
            assert len(allrows)<=size and g.p.v['dtp_b_last']==len(allrows)
        assert allrows==g.users[:size] and not g.called
        while enabled(g,'dtp_b_prev'):click(g,'dtp_b_prev')
        assert rows(g)==allrows[:10]
        click(g,'dtp_b_refresh');assert rows(g)==allrows[:10] and not g.called
        click(g,OK[0]);assert g.called==[234];cleared(g)
    g=Room();g.ais.clear();panel(g);click(g,'dtp_b_next');g.ais.add(g.a)
    click(g,'dtp_b_next');assert shown(g,'dtp_b_warning') and g.p.v['dtp_b_skip']==0
    assert g.a not in rows(g) and not g.called
    g=Room();g.p.links['type']='no_country';g.ais.update([g.a,g.b]);panel(g)
    assert not rows(g) and shown(g,'dtp_b_empty') and not enabled(g,OK[0])
    click(g,OK[0],force=True);assert not g.called
    g=Room();g.ais.clear()
    for c,t in zip(g.users,['dtp_gamemaster','fallen_empire','awakened_fallen_empire','default','no_country']):
        c.links['type']=t
    g.ais=set(g.users[5:]);panel(g);assert rows(g)==g.users[:4]
    print('OK — 0–24 eligible empires, one or more pages, refresh, groups with AI, empire types')
def test_stale():
    for change in range(4):
        g=Room();panel(g)
        if change==0:g.ais.add(g.a)
        if change==1:g.ais.remove(g.users[3])
        if change==2:g.ais.add(g.a);g.ais.remove(g.users[3])
        if change==3:g.users.remove(g.b)
        click(g,OK[0])
        assert not g.called and shown(g,'dtp_b_warning') and rows(g)==[u for u in g.users if u not in g.ais]
        click(g,OK[0]);assert g.called==[234];cleared(g)
    g=Room();panel(g);a=g.a;a.flags.add('dtp_perm_res');a.v.update(dtp_tab=3,dtp_amount=25,dtp_years=5,dtp_res=1)
    click(g,OPS[0],a)
    assert shown(g,'dtp_b_stale') and not shown(g,'dtp_b_row1') and not enabled(g,OK[0])
    assert enabled(g,OK[0],a) and g.targets['dtp_b_a'] is g.b
    click(g,'dtp_b_recover');assert not g.called and g.targets['dtp_b_reader'] is g.p and g.targets['dtp_b_a'] is a
    click(g,OK[0],a,True);assert not g.called and enabled(g,OK[0])
    click(g,OK[0]);assert g.called==[234];cleared(g)
    g=Room();panel(g);g.p.flags.discard('dtp_open');g.run(F['dtp_vsync'],[g.p]);cleared(g)
    assert g.p.v['dtp_tab']==3
    g=Room();panel(g);g.tab(2);g.run(F['dtp_vsync'],[g.p]);cleared(g);assert g.p.v['dtp_tab']==2
    print('OK — changed membership including a same-size swap, stale admin, navigation, closing')
def test_roles():
    g=Room();g.dispatch(3);g.context()
    def frames():
        return {d['name'][11:]for d in main if d['name'].startswith('dtp_b_line_')and visible(g,d)}
    assert frames()=={'a2','b3'} and shown(g,'dtp_b_recipient1')
    g.hitnew('swap');assert frames()=={'b2','a3'}
    g.targets['dtp_rcp_1']=g.b
    assert shown(g,'dtp_b_both') and frames()=={'a3'}
    assert visible(g,next(d for d in main if d['name']=='dqldww2u'))
    panel(g);assert rows(g).count(g.b)==1 and shown(g,'dtp_b_aa3') and shown(g,'dtp_b_bb3')
    click(g,'dtp_b_cancel');g.tab(2)
    click(g,'dtp_b_stock');click(g,'dtp_b_bonus');assert g.called==[5,235]
    g=Room();g.dispatch(3);g.hitnew('filter1_0',p=g.a);g.context()
    assert not frames()
    g=Room();g.tab(4);p=g.p
    def names():
        return {d['buttonText'] for d in main if d['name'].startswith(('dtp_b_empire','dtp_b_world','dtp_b_fleet')) and visible(g,d)}
    for j in range(1,17):
        p.v.update(dtp_pidx=j,dtp_modpage=1)
        for tag in ('tc','tf','tp'):g.targets.pop('dtp_'+tag+'_'+str(j),None)
        assert names()=={'dtp_b_missing_empire','dtp_b_missing_world','dtp_b_missing_fleet'}
        for tag,z in [('tc',g.b),('tp',g.space[1]),('tf',g.space[0])]:g.targets['dtp_'+tag+'_'+str(j)]=z
        assert names()=={'dtp_b_empire%d_id'%j,'dtp_b_world%d_own'%j,'dtp_b_fleet%d_own'%j}
        g.targets['dtp_tp_'+str(j)]=g.space[2];p.v['dtp_modpage']=2
        assert names()=={'dtp_b_empire%d_id'%j,'dtp_b_world%d_free'%j}
    print('OK — A/B, same empire, swap, filters, shortcuts, 16 independent targets, different owners and missing objects')
def test_layout():
    for path in (M,M.parent/'dtp_toolpack_uiod'):
        f=path/'interface/dtp_planet_editor.gui'
        if not f.exists():continue
        chunk=rd(f).split('name = "dtp_root"')[1].split('name = "dtp_marks_grip"')[0]
        assert all(line.count('{')==line.count('}') for line in chunk.splitlines() if 'effectbuttonType={' in line)
        controls0=[d for d in controls(chunk) if d['w']>1 and d['x']>=-680]
        for d in controls0:
            if d['name'].startswith('dtp_b_line_'):assert 'alwaysTransparent' in d
            if 'dtp_b_picker' in d.get('tooltipText',''):assert 'alwaysTransparent' not in d
        def state(g):
            g.context()
            hits=[d for d in controls0 if 'tooltipText'in d and 'alwaysTransparent' not in d and visible(g,d)]
            # Inherited resource images and labels share a tooltip with the
            # button beneath. Only different actions can obstruct one another.
            for j,a in enumerate(hits):
                for b in hits[:j]:
                    if a['effect']!=b['effect']:check_overlap([a,b])
            return {d['name']for d in hits}
        g=Room();p=g.player;g.dispatch(3)
        assert {'dtp_b_recipient1','dtp_b_bonus','dtp_b_stock'}<=state(g)
        g.targets.pop('dtp_tc_1')
        assert shown(g,'dtp_b_roles') and not enabled(g,'dtp_b_bonus') and not enabled(g,'dtp_b_stock')
        click(g,'dtp_b_bonus',force=True);assert not g.called
        g=Room();p=g.player;g.dispatch(3);g.ais.add(p)
        assert 'dqylr7f8'in state(g) and 'dq02x1bl'not in state(g)
        g=Room();g.tab(3);assert set(OPS[:2])<=state(g)
        g.tab(4);state(g);g.p.v['dtp_modpage']=2;state(g)
        for i,k in enumerate(OK):
            g=Room();g.ais.clear();panel(g,i)
            seen=state(g)
            assert {k,'dtp_b_cancel','dtp_b_refresh','dtp_b_next','dtp_b_prev'}<=seen
            assert not (set(OPS)&seen) and set(OK)&seen=={k}
            assert sum(1 for s in seen if s.startswith('dtp_b_row'))==10
            click(g,'dtp_b_next');click(g,'dtp_b_next')
            assert sum(1 for s in state(g) if s.startswith('dtp_b_row'))==4
    for folder in (M/'localisation').iterdir():
        terms={k:v for f in folder.glob('*.yml') for k,v in re.findall(r'(?m)^ (\w+):0 "(.*)"$',rd(f))}
        for j in range(1,11):
            assert '[dtp_cl_%d.GetRealName]'%j in terms['dtp_b_picker%d'%j]
            assert '[dtp_b_row_%d.GetRealName]'%j in terms['dtp_b_row%d'%j]
        for j in range(1,17):
            assert '[dtp_tc_%d.GetRealName]'%j in terms['dtp_b_recipient%d'%j]
            assert '[dtp_tp_%d.Owner.GetRealName]'%j in terms['dtp_b_world%d_own'%j]
            assert '[dtp_tf_%d.Owner.GetRealName]'%j in terms['dtp_b_fleet%d_own'%j]
        for j in range(1,20):
            def label(m):return terms[m[1]]
            line=re.sub(r'\$(\w+)\$',label,terms['dtp_b_res%d'%j])
            assert line.count('£')==2 and '[From.dtp_u_n]' in line,(folder,line)
    print('OK — hit areas and page controls, missing A, name and owner labels, resource tokens in ten languages')
if __name__=='__main__':
    test_grants();test_pages();test_stale();test_roles();test_layout()
