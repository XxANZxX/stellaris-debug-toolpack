#!/usr/bin/env python3
"""Read the actual generated clauses through the DTP simulation harness.
Usage: python3 -B tools/test_active.py. No game files or network required."""
from test_gifts import *
import re
items=catalog(M)
def a(g,k,p=None,force=False):click(g,'dtp_a_'+k,p,force)
def populated(g,p=None):
    p=p or g.p
    return [(g.targets['dtp_a_r_%d_%s'%(p.v['dtp_pidx'],j)],p.v['dtp_a_id'+str(j)]) for j in range(1,7) if p.v['dtp_a_id'+str(j)]]
def add(g,u,i):
    row=items[i-1]
    sub={2:g.worlds[u][:2],3:g.ships[u][:2]}.get(row.cat,[u])
    for place in sub:g.mods[place][row.key]=(-8,1800)
    return sub
def coverage():
    g=Sandbox();p=g.player;u=g.a
    first=g.passes
    a(g,'home')
    # The existing first-use seat allocator has a separate country pass.
    assert g.passes==first+2
    old=g.passes
    a(g,'refresh');assert g.passes==old+1
    assert shown(g,'dtp_a_empty') and not shown(g,'dtp_a_confirm')
    places={i:add(g,u,i) for i in range(1,99)}
    g.mods[u]['dtp_gm_role']=(1,-1)
    g.mods[u][items[117].key]=(1,360)
    g.mods[g.worlds[u][0]][items[-1].key]=(1,360)
    g.stock[u,'energy']=1000
    add(g,g.b,1)
    a(g,'refresh')
    assert p.v['dtp_a_n']==99 and p.v['dtp_a_empires']==2
    before=g.passes
    a(g,'only')
    assert g.passes==before and p.v['dtp_a_n']==98 and p.v['dtp_a_empires']==1
    assert not enabled(g,'dtp_a_prev')
    for cat,num in enumerate([36,36,7,19],1):
        a(g,'f'+str(cat));assert p.v['dtp_a_n']==num
        assert all(items[i-1].cat==cat for user,i in populated(g))
    a(g,'f0');seen=populated(g)
    while enabled(g,'dtp_a_next'):
        a(g,'next');seen+=populated(g)
    assert seen==[(u,i)for i in range(1,99)]
    assert p.v['dtp_a_page']==17 and p.v['dtp_a_pages']==17
    a(g,'prev');assert p.v['dtp_a_page']==16
    a(g,'f0_on')
    # One row may include more than one object. No other owner, native
    # modifier, protected role or stock should be modified.
    for i in range(1,99):
        assert populated(g)[0]==(u,i)
        a(g,'hit1');assert p.v['dtp_a_chosen']==i
        assert all(items[i-1].key in g.mods[y]for y in places[i])
        a(g,'confirm');assert not shown(g,'dtp_a_confirm')
        assert p.v['dtp_a_out']==1 and p.v['dtp_a_n']==98-i
        assert all(items[i-1].key not in g.mods[y]for y in places[i])
        a(g,'confirm',force=True);assert p.v['dtp_a_n']==98-i and p.v['dtp_logcode_1']==127
    assert shown(g,'dtp_a_empty') and g.mods[g.b][items[0].key]==(-8,1800)
    assert set(g.mods[u])=={'dtp_gm_role',items[117].key} and items[-1].key in g.mods[g.worlds[u][0]]
    assert g.stock[u,'energy']==1000 and not g.writes
    a(g,'everyone');assert populated(g)==[(g.b,1)]
    assert g.targets['dtp_tc_1'] is g.a and g.targets['dtp_rcp_1'] is g.b
    print('OK — 98/98 IDs including penalties, 17 pages, scope filters, aggregated planets and fleets, separate confirmation, replay, journal, protected native effects, roles, stock and A/B')
def concurrent():
    g=Sandbox();admin=g.a
    add(g,g.a,1);add(g,g.b,37);add(g,g.b,73)
    a(g,'home');a(g,'hit1')
    a(g,'home',admin)
    assert populated(g,admin)==[(g.b,37)] and not enabled(g,'dtp_a_f1',admin)
    a(g,'hit1',admin);admin.flags.add('dtp_perm_fleet')
    admin.flags.discard('dtp_perm_planet')
    a(g,'confirm',admin,True)
    assert g.mods[g.worlds[g.b][0]] and populated(g,admin)==[(g.b,73)]
    assert g.p.v['dtp_a_chosen']==1
    a(g,'confirm');assert not g.mods[g.a]
    a(g,'hit1');a(g,'cancel');a(g,'confirm',force=True)
    assert populated(g)==[(g.b,37),(g.b,73)]
    a(g,'hit1');g.targets['dtp_a_r_1_1']=g.a
    a(g,'confirm');assert g.p.v['dtp_a_out']==2 and populated(g)[0]==(g.b,37)
    a(g,'hit1')
    for y in g.worlds[g.b]:g.mods[y].clear()
    a(g,'confirm');assert g.p.v['dtp_a_out']==2 and populated(g)==[(g.b,73)]
    a(g,'hit1');a(g,'refresh');assert not shown(g,'dtp_a_confirm')
    a(g,'hit1');g.targets.pop('dtp_a_pin_1')
    a(g,'confirm');assert g.p.v['dtp_a_out']==2 and populated(g)==[(g.b,73)]
    a(g,'hit1');admin.flags.discard('dtp_perm_fleet')
    a(g,'confirm',admin,True);assert shown(g,'dtp_a_fault',admin)
    assert populated(g)==[(g.b,73)]
    press(g,'home');assert not any(k.startswith('dtp_a_r_1_') or k in ['dtp_a_pin_1','dtp_a_owner_1']for k in g.targets)
    assert 'dtp_a_owner_2' in g.targets
    for j in range(1,17):
        g=Sandbox();g.p.v['dtp_pidx']=j;add(g,g.users[3],98)
        if j==2:g.a.v['dtp_pidx']=1
        a(g,'home');assert populated(g)==[(g.users[3],98)]
        a(g,'hit1');assert g.targets['dtp_a_pin_'+str(j)] is g.users[3]
        a(g,'confirm');assert shown(g,'dtp_a_empty')
    print('OK — independent seats 1-16, two operators, expiry, revoked access, missing and replaced targets, navigation cleanup')
def pages():
    g=Sandbox()
    for u in g.users[:7]:add(g,u,1)
    a(g,'home');a(g,'next');assert populated(g)==[(g.users[6],1)]
    a(g,'hit1');a(g,'confirm');assert g.p.v['dtp_a_page']==1 and len(populated(g))==6
    a(g,'only');a(g,'hit1');g.targets['dtp_tc_1']=g.b
    a(g,'confirm')
    assert g.p.v['dtp_a_out']==2 and g.mods[g.a] and g.mods[g.b]
    g.targets.pop('dtp_tc_1');a(g,'refresh');assert shown(g,'dtp_a_empty')
    print('OK — removing last row on last page, changing A, missing A')
def roundtrip():
    from test_calc import typ
    from test_gifts import calc
    g=Sandbox();press(g,'home');press(g,'cat4');typ(g,'137')
    calc(g,'T5')
    assert g.p.v['dtp_g_amt']==137
    keys=['dtp_g_amt','dtp_g_y','dtp_g_cat','dtp_g_page']
    expect=[g.p.v[k]for k in keys]
    a(g,'home');press(g,'home')
    assert [g.p.v[k]for k in keys]==expect and g.p.v['dtp_g_mode']==0
    assert not g.writes and 'dtp_a_open' not in g.p.flags
    print('OK — switching between panels preserves grant settings without applying them')
def layouts83():
    for path in (M,M.parent/'dtp_toolpack_uiod'):
        f=path/'interface/dtp_planet_editor.gui'
        if not f.exists():continue
        txt=rd(f).split('name = "dtp_root"')[1].split('name = "dtp_marks_grip"')[0]
        ui=list(controls(txt))
        limits=next(d['h']for d in ui if d['name']=='dqsy9yxc')
        arts={int(d['name'][9:]):d['quadTextureSprite'] for d in ui if re.fullmatch('dtp_g_ico[0-9]+',d['name'])}
        g=Sandbox()
        def verify():
            g.context();before=(g.passes,g.scans)
            visible_now=[d for d in ui if d['w']>1 and d['effect'] in B and visible(g,d)]
            assert before==(g.passes,g.scans)
            clickables=[d for d in visible_now if 'tooltipText'in d and 'alwaysTransparent'not in d]
            check_overlap(clickables)
            for d in visible_now:
                n=d['name']
                if not n.startswith('dtp_a_'):continue
                assert d['x']>=-668 and d['x']+d['w']<=198 and d['y']>=56 and d['y']+d['h']<=limits+56,n
                assert 'alwaysTransparent'in d or d.get('tooltipText'),n
            for j,(u,i) in enumerate(populated(g),1):
                hit=[d for d in clickables if d['name'] in ('dtp_a_hit'+str(j),'dtp_a_hit_on'+str(j))]
                art=[d for d in visible_now if d['name'].startswith('dtp_a_fx'+str(j)+'_')and d['name'].endswith('_ico')]
                assert len(art)==len(hit)==1 and art[0]['quadTextureSprite']==arts[i]
                labels=[d for d in visible_now if d['name'].startswith('dtp_a_c'+str(j)+'_')]
                assert len(labels)==1 and labels[0]['name'].endswith('pct')==bool(items[i-1].pct)
                assert hit[0]['y']<=art[0]['y'] and art[0]['y']+art[0]['h']<=hit[0]['y']+hit[0]['h']
        a(g,'home');verify()
        for i in (1,3,37,48,73,80,98):add(g,g.b,i)
        a(g,'refresh');verify();a(g,'hit4');verify();a(g,'next');verify();a(g,'prev');verify()
    print('OK — empty, full, selected and partial pages, icon matching and interactive rectangles, base and UIOD')
if __name__=='__main__':
    pages();concurrent();roundtrip();layouts83();coverage()

