#!/usr/bin/env python3
"""Exercise the actual generated clauses. Engine modifiers, fleets, planets
and stock are represented in memory. This cannot verify game input, multiplayer or rendering."""
from test_groups import *
from test_quick_marks import Entity
from gifts70 import catalog
import collections
class Sandbox(Room):
    def __init__(self):
        super().__init__()
        self.mods=collections.defaultdict(dict)
        self.worlds=collections.defaultdict(list)
        self.ships=collections.defaultdict(list)
        for u in self.users:
            self.worlds[u]=[Entity(u.id+'w'+str(i),'planet') for i in range(3)]
            self.worlds[u][-1].flags.add('empty')
            u.links['capital_scope']=self.worlds[u][0]
            self.worlds[u][0].links['owner']=u
            self.ships[u]=[Entity(u.id+'f'+str(i),'fleet') for i in range(3)]
            self.ships[u][-1].flags.add('dtp_pick_tool')
        self.writes=[]
    def scope(self,k,path):
        if k=='prevprev':return path[-3]
        return super().scope(k,path)
    def pred(self,k,v,path):
        x=path[-1]
        if k=='any_owned_planet':return any(self.test(v,path+[y])for y in self.worlds[x])
        if k=='any_owned_fleet':return any(self.test(v,path+[y])for y in self.ships[x])
        if k=='has_modifier':return v in self.mods[x]
        if k=='is_colony':return ('empty'not in x.flags)==(v=='yes')
        if k=='has_fleet_flag':return v in x.flags
        return super().pred(k,v,path)
    def run(self,nodes,path):
        x=path[-1]; chunk=[]
        for a in nodes:
            k,o,v=a
            if k not in ('every_owned_planet','every_owned_fleet','add_modifier','remove_modifier'):
                chunk.append(a);continue
            if chunk:super().run(chunk,path);chunk=[]
            if k.startswith('every_owned_'):
                for y in (self.worlds if k.endswith('planet')else self.ships)[x]:
                    if self.test(obj(v).get('limit',[]),path+[y]):self.run(v,path+[y])
            elif k=='remove_modifier':self.mods[x].pop(v,None)
            else:
                d=obj(v);mod=d['modifier']
                assert mod not in self.mods[x],(mod,x)
                self.mods[x][mod]=(self.val(d.get('multiplier','1'),path),int(d['days'])*self.val(d.get('time_multiplier','1'),path))
                self.writes.append((x,mod))
        if chunk:super().run(chunk,path)
def press(g,key,force=False):click(g,'dtp_g_'+key,force=force)
def calc(g,keys):
    # 12.8.8 calculator: A/T choose the amount or term field, digits, '-' minus, '<' erase, 'C' clear, 'Z' 000
    for ch in keys:
        if ch in 'AT':
            for n in (('fieldo',) if ch=='A' else ('tfo','tfo0')):
                if shown(g,'dtp_g_'+n):click(g,'dtp_g_'+n)
        elif ch.isdigit():click(g,'dtp_g_'+('q' if 'dtp_kbd_off' in g.p.flags else 'k')+ch)
        else:click(g,'dtp_g_'+{'-':'kneg','<':'kbs','C':'kclr','Z':'k000'}[ch])
def choose(g,n,op='execute'):
    for no in n:go(g,'plus'+str(no))
    go(g,'review')
    assert shown(g,'dtp_g_'+op) and g.p.v['dtp_b_total']==len(n)
    assert rows(g)==[g.users[t-1]for t in n]
    press(g,op)
    assert g.p.v['dtp_tab']==19 and 'dtp_b_wait' not in g.p.flags
def allitems():
    g=Sandbox();p=g.player;press(g,'home')
    for r in catalog(M):
        if p.v['dtp_g_cat']!=r.cat:press(g,'cat'+str(r.cat))
        if p.v['dtp_g_page']!=r.page:press(g,'jump2' if r.cat==7 else 'next')
        press(g,'entry'+str(r.i))
        assert not pick(g) and not enabled(g,'dtp_v_review')
        g.writes=[]
        choose(g,[2,4])
        assert p.v['dtp_logcode_1']==126 and p.v['dtp_v_log1']==2 and 'dtp_log1_tgt'not in g.targets
        before=len(g.writes);press(g,'execute',True);assert len(g.writes)==before
        if r.cat==5:
            assert not g.writes
            assert all(g.stock[(u,r.key)]==(1000 if j in (1,3) else 0)for j,u in enumerate(g.users))
            continue
        targets=[g.a,g.users[3]]
        if r.cat==7:targets=[g.worlds[u][0]for u in targets]
        if r.cat in (2,3):targets=[y for u in targets for y in (g.worlds if r.cat==2 else g.ships)[u][:2]]
        assert g.writes==[(u,r.key)for u in targets],(r,g.writes)
        assert all(g.mods[u][r.key]==(p.v['dtp_g_amt'],1800)for u in targets)
        if r.cat<=4:
            assert p.v['dtp_g_n'+str(r.slot)]==2
            press(g,'active');press(g,'entry'+str(r.i))
            assert rows(g)==[g.a,g.users[3]] and not shown(g,'dtp_g_execute')
            press(g,'revoke')
            assert p.v['dtp_logcode_1']==127 and p.v['dtp_v_log1']==2 and p.v['dtp_g_n'+str(r.slot)]==0
            assert not any(r.key in t for t in g.mods.values())
            assert not enabled(g,'dtp_g_entry'+str(r.i))
            press(g,'grant')
        else:
            assert not enabled(g,'dtp_g_active')
            press(g,'entry'+str(r.i))
            assert p.v['dtp_v_pool']==len(g.users)-2
            click(g,'dtp_b_cancel')
        assert g.targets['dtp_tc_1']is g.a and g.targets['dtp_rcp_1']is g.b
    print('OK — 511 grants to a player and AI, 98 single revocations, 19 stock balances, 24 native empire and 370 capital effects, colony and fleet exclusions, A/B and journal')
def safety():
    g=Sandbox();p=g.p
    press(g,'home');calc(g,'A25-TC')
    press(g,'entry1');go(g,'plus2');go(g,'review')
    p.v['dtp_g_amt']=1
    assert not enabled(g,'dtp_g_execute')
    press(g,'execute',True)
    assert not g.writes
    calc(g,'A25-');press(g,'entry1')
    choose(g,[1,2])
    assert g.mods[g.a]['dtp_uc_research']==(-25,-1)
    g.mods[g.worlds[g.b][0]]['dtp_up_stab']=(50,1800)
    g.mods[g.ships[g.b][0]]['dtp_uf_fire']=(20,1800)
    g.mods[g.a]['fleet_maneuvers']=(1,-1)
    g.mods[g.a]['dtp_gm_role']=(1,-1)
    g.stock[(g.b,'energy')]=127
    press(g,'wipe');assert rows(g)==[p,g.a,g.b]
    g.mods[g.b]['dtp_inc_energy']=(50,360)
    g.mods[g.users[4]]['dtp_inc_unity']=(25,1800)
    press(g,'revoke')
    assert 'dtp_b_changed' in p.flags and rows(g)==[p,g.a,g.b,g.users[4]]
    go(g,'open');go(g,'minus1');go(g,'review')
    assert rows(g)==[g.a,g.b,g.users[4]]
    press(g,'revoke')
    assert g.mods[p] and set(g.mods[g.a])=={'dtp_gm_role','fleet_maneuvers'}
    assert not g.mods[g.ships[g.b][0]] and not g.mods[g.worlds[g.b][0]] and not g.mods[g.b] and not g.mods[g.users[4]]
    assert g.stock[(g.b,'energy')]==127
    press(g,'wipe');click(g,'dtp_b_cancel');assert g.mods[p]
    press(g,'wipe');p.flags.discard('dtp_host');p.flags.add('dtp_perm_res')
    assert not enabled(g,'dtp_g_revoke')
    press(g,'revoke',True);assert g.mods[p]
    assert not enabled(g,'dtp_g_cat2') and not enabled(g,'dtp_g_wipe')
    press(g,'cat5');press(g,'entry99');go(g,'people');go(g,'review')
    p.flags.discard('dtp_perm_res');press(g,'execute',True)
    assert g.stock[(g.b,'energy')]==127
    print('OK — permission loss, parameter lock, permanent negative modifier, membership changes, selection exclusions, cancel and bulk removal allowlist')
def layouts():
    for path in (M,M.parent/'dtp_toolpack_uiod'):
        f=path/'interface/dtp_planet_editor.gui'
        if not f.exists():continue
        chunk=rd(f).split('name = "dtp_root"')[1].split('name = "dtp_marks_grip"')[0]
        allui=[d for d in controls(chunk) if d['w']>1]
        def frame(g):
            g.context()
            hits=[d for d in allui if ('tooltipText'in d and 'alwaysTransparent'not in d or d['name'].startswith('dtp_g_')) and visible(g,d)]
            for j,a in enumerate(hits):
                for b in hits[:j]:
                    if a['effect']!=b['effect']:check_overlap([a,b])
            return {d['name']for d in hits}
        g=Sandbox();press(g,'home')
        records=catalog(M)
        for c in range(1,8):
            if g.p.v['dtp_g_cat']!=c:press(g,'cat'+str(c))
            for page in (range(1,20) if c==7 else [1,2]if c in (1,2,6)else [1]):
                if page>=2:press(g,'jump2' if c==7 else 'next')
                seen=frame(g)
                assert {n for n in seen if n.startswith('dtp_g_entry')}=={'dtp_g_entry'+str(t.i) for t in records if t.cat==c and t.page==page}
                if c<5:press(g,'active');frame(g);press(g,'grant')
        press(g,'jump0');assert g.p.v['dtp_g_page']==14
        press(g,'jump3');assert g.p.v['dtp_g_page']==19 and not enabled(g,'dtp_g_jump2')
        press(g,'cat1');press(g,'entry1');frame(g);go(g,'plus1');go(g,'review')
        assert {'dtp_g_execute','dtp_g_detail1','dtp_g_purpose1'}<=frame(g) and shown(g,'dtp_tag_keep1') and not shown(g,'dtp_tag_revoke1')
        assert chunk.index('name="dtp_b_info"') < chunk.index('name="dtp_g_purpose1"')
        press(g,'execute');press(g,'wipe')
        assert {'dtp_g_revoke','dtp_g_wipe_note','dtp_g_wipe_title'}<=frame(g)
        assert shown(g,'dtp_tag_revoke1') and not shown(g,'dtp_tag_keep1')
        click(g,'dtp_b_cancel');g.tab(7)
        for flag in [0,1]:
            if flag:g.p.flags.add('dtp_u_fed')
            seen=frame(g)
            assert 'dqhj12tj'in seen
            assert shown(g,'dtp_diplomacy_all_label')==bool(not flag)
    print('OK — all catalog pages, both modes, group preview, removal, diplomacy, base and patch')
if __name__=='__main__':safety();allitems();layouts()

