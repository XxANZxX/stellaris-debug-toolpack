#!/usr/bin/env python3
"""DTP 12.5.0. Evaluate actual generated picker, journal and reward loops.
The native effects on each visited empire are the simulation boundary."""
from test_recipients import *
from test_quick_marks import country
import random,copy
def go(g,n,p=None,force=False):click(g,'dtp_v_'+n,p,force)
def pick(g,p=None):
    p=p or g.p
    result=[x for x in g.users if 'dtp_v_pick_'+str(p.v['dtp_pidx'])in x.flags and x.links.get('type','default')!='excluded']
    assert len(result)==p.v['dtp_v_count'],(result,p.v)
    return result
def custom(g,i=0):
    panel(g,i);go(g,'open')
    assert not any(shown(g,k)for k in OK)
    assert 'dtp_v_edit'in g.p.flags and pick(g)==g.users[:3]
def routes():
    for i,op in enumerate(OPS):
        g=Room();p=g.player;custom(g,i)
        go(g,'clear');assert not enabled(g,'dtp_v_review')
        go(g,'review',force=True);assert 'dtp_v_edit'in p.flags
        old=g.passes
        go(g,'plus2');go(g,'plus4');go(g,'plus4',force=True)
        assert pick(g)==[g.a,g.users[3]] and g.passes==old
        go(g,'next');go(g,'plus2');go(g,'next');go(g,'plus4')
        users=[g.a,g.users[3],g.users[11],g.users[23]]
        assert pick(g)==users;go(g,'review')
        assert rows(g)==users and not g.rewards
        go(g,'review',force=True);assert not g.rewards
        click(g,OK[i]);click(g,OK[i],force=True)
        assert g.rewards==[('dtp_v_reward_'+str(i+1),x) for x in users]
        assert g.called==[ACT[i]] and p.v['dtp_v_log1']==p.v['dtp_v_last']==4 and 'dtp_log1_tgt' not in g.targets
        assert p.v['dtp_logcode_1']==[120,121,122,123,124,125][i]
        assert not any('dtp_v_pick_1'in x.flags or 'dtp_v_ai'in x.flags for x in g.users)
        cleared(g)
        assert g.targets['dtp_tc_1']is g.a and g.targets['dtp_rcp_1']is g.b
        panel(g);click(g,OK[0])
        assert p.v['dtp_v_log1']==3 and p.v['dtp_v_log2']==4
    print('OK — 6 group grants, three pages, empty/duplicate/stale commands, no repeated rewards, journal counts, 0 roster scans per row')
def presets():
    g=Room();g.users[6].links['type']='excluded'
    custom(g);go(g,'ai');assert len(pick(g))==20
    go(g,'invert');assert pick(g)==g.users[:3]
    assert not enabled(g,'dtp_v_fed');go(g,'fed',force=True);assert pick(g)==g.users[:3]
    g.union(g.a,g.users[5],g.b);go(g,'fed');assert pick(g)==[g.a,g.b,g.users[5]]
    go(g,'save1')
    g.users[3].links['overlord']=g.a;g.users[7].links['overlord']=g.a;g.users[8].links['overlord']=g.b
    go(g,'subs');assert pick(g)==[g.users[3],g.users[7]]
    go(g,'save2');go(g,'people');assert pick(g)==g.users[:3]
    click(g,'dtp_b_cancel');assert not g.rewards;cleared(g)
    g=copy.deepcopy(g);custom(g);go(g,'load1');assert pick(g)==[g.a,g.b,g.users[5]]
    go(g,'load2');assert pick(g)==[g.users[3],g.users[7]]
    g.users[7].links['type']='excluded';go(g,'load2');assert pick(g)==[g.users[3]]
    go(g,'review');assert rows(g)==[g.users[3]]
    g.ais.remove(g.users[3]);click(g,OK[0]);assert not g.rewards and shown(g,'dtp_b_warning')
    go(g,'open');go(g,'plus1');go(g,'review');assert rows(g)==[g.p,g.users[3]]
    g.users.remove(g.users[3]);click(g,OK[0]);assert not g.rewards and rows(g)==[g.p]
    click(g,OK[0]);assert g.rewards==[('dtp_v_reward_1',g.p)]
    print('OK — all presets, saved groups 1 and 2, restored model state, excluded/vanished empires and AI takeover')
def seats():
    g=Room();a=g.a;a.flags.add('dtp_perm_res');a.v.update(dtp_tab=3,dtp_amount=25,dtp_res=1,dtp_years=5)
    custom(g);go(g,'clear');go(g,'plus4');go(g,'save1')
    click(g,OPS[0],a);go(g,'open',a)
    assert not enabled(g,'dtp_v_load1',a)
    go(g,'clear',a);go(g,'plus2',a);go(g,'save1',a)
    assert pick(g)==[g.users[3]] and pick(g,a)==[a]
    go(g,'minus2',None,True);assert pick(g,a)==[a] and pick(g)==[g.users[3]]
    click(g,'dtp_b_recover');go(g,'review');assert rows(g)==[g.users[3]]
    click(g,OK[0]);assert g.rewards==[('dtp_v_reward_1',g.users[3])]
    click(g,'dtp_b_recover',a);go(g,'load1',a);go(g,'review',a)
    assert g.targets['dtp_b_row_1']is a
    a.flags.discard('dtp_perm_res');click(g,OK[0],a,True);assert len(g.rewards)==1
    for j in range(1,17):
        g=Room();g.a.v['dtp_pidx']=17-j;g.p.v['dtp_pidx']=j
        if j==1:g.targets['dtp_tc_1']=g.b
        custom(g);go(g,'clear');go(g,'plus5');go(g,'save1');go(g,'clear')
        assert 'dtp_v_bank1_'+str(j) in g.users[4].flags
        go(g,'load1');go(g,'review');click(g,OK[0]);assert [e for _,e in g.rewards]==[g.users[4]]
    print('OK — independent selections and saved groups for 16 seats, two admins, stale view, rights revoked')
def geometry():
    for path in (M,M.parent/'dtp_toolpack_uiod'):
        f=path/'interface/dtp_planet_editor.gui'
        if not f.exists():continue
        chunk=rd(f).split('name = "dtp_root"')[1].split('name = "dtp_marks_grip"')[0]
        ui=[d for d in controls(chunk) if d['w']>1 and d['x']>=-680 and 'tooltipText'in d and 'alwaysTransparent'not in d]
        g=Room();custom(g)
        for k in ['people','ai','clear','invert','next','next','prev','save1','load1','review']:
            go(g,k);items=[d for d in ui if visible(g,d)];check_overlap(items)
            seen={d['name']for d in items}
            if k!='review':
                assert 'dtp_v_review'in seen and not seen.intersection(OK)
                for j in range(1,11):
                    if 'dtp_b_row_'+str(j)in g.targets:
                        assert sum('dtp_v_'+q+str(j)in seen for q in ('plus','minus'))==1
            else:assert 'dtp_v_open'in seen and 'dtp_v_review'not in seen
    print('OK — group editor hit areas in base GUI and UIOD, edit versus review separation')
def stress():
    g=Room();g.users.extend([country('extra_%d'%j) for j in range(976)]);g.ais.update(g.users[24:])
    custom(g);go(g,'ai');assert len(pick(g))==997
    go(g,'next');go(g,'plus1',force=True);go(g,'minus2');go(g,'review')
    assert g.p.v['dtp_b_total']==996
    click(g,OK[0]);assert len(g.rewards)==len(set(g.rewards))==996
    assert {x for _,x in g.rewards}==g.ais-{g.users[11]}
    print('OK — synthetic 1,000-empire roster, 996 distinct selected targets')
if __name__=='__main__':routes();presets();seats();geometry();stress()
