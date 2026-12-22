#!/usr/bin/env python3
"""Offline check of the hyperlanes panel (12.10.0): the generated scripts run in the model of test_quick_marks.py. Not a Stellaris runtime."""
from pathlib import Path
import sys, re, random

D=Path(__file__).resolve().parent; src=(D/'test_quick_marks.py').read_text(encoding='utf-8')
G=globals(); G["__file__"]=str(D/"test_quick_marks.py"); exec(compile(src[:src.index("\ndef suite")],"quick","exec"),G)
E2=defs(M/'common/scripted_effects/dtp_lanes.txt'); F.update(E2); T.update(defs(M/'common/scripted_triggers/dtp_lanes.txt')); LB=defs(M/'common/button_effects/dtp_lanes.txt'); LE=obj(defs(M/'events/dtp_lanes.txt')['country_event'])

class Lanes(Model):
    def link(s,a,b):
        assert a is not b and b not in a.neighbors,('lane exists',a,b); a.neighbors.append(b); b.neighbors.append(a)
    def cut(s,a,b): assert b in a.neighbors,('no lane',a,b); a.neighbors.remove(b); b.neighbors.remove(a)
    def pred(s,k,v,p):
        if k=='has_hyperlane_to': return s.scope(v,p) in p[-1].neighbors
        return Model.pred(s,k,v,p)
    def run(s,nodes,p):
        x=p[-1]; buf=[]
        def flush():
            if buf: Model.run(s,buf[:],p); buf.clear()
        for n in nodes:
            k,o,v=n
            if k in('add_hyperlane','remove_hyperlane'):
                flush(); d=obj(v); (s.link if k[0]=='a' else s.cut)(s.scope(d['from'],p),s.scope(d['to'],p))
            elif k=='random_system':
                flush(); c=[q for q in s.space if s.test(obj(v).get('limit',[]),p+[q])]
                if c: s.run(v,p+[random.choice(c)])
            elif k=='random_neighbor_system_euclidean':
                flush(); i=s.space.index(x); c=[q for q in s.space[max(0,i-6):i+7] if s.test(obj(v).get('limit',[]),p+[q])]
                if c: s.run(v,p+[random.choice(c)])
            elif k=='dtp_u_push': flush(); s.pushes+=1
            elif k=='country_event':
                flush()
                if obj(v)['id']=='dtph.1':
                    st=(s.actor,s.root,s.local); s.actor=s.root; s.root=x; s.local={}
                    if s.test(LE['trigger'],[x]): s.run(LE['immediate'],[x])
                    s.actor,s.root,s.local=st
                else: s.refresh+=1
            else: buf.append(n)
        flush()
    def press(s,n,force=False):
        s.actor=s.root=c=s.player; s.local={}; d=obj(LB[n]); assert s.test(d['potential'],[c]),n; ok=s.test(d['allow'],[c])
        if ok or force: s.run(d['effect'],[c])
        return ok
def lanes(g): return {frozenset((a.id,b.id)) for a in g.space for b in a.neighbors}
def fresh(n=40,seed=0):
    random.seed(seed); g=Lanes(n); g.pushes=g.refresh=0
    for s in g.space: s.neighbors=[]
    for i in range(1,n): g.link(g.space[i],g.space[random.randrange(max(0,i-5),i)])
    c=g.player; c.flags.add('dtp_q_open'); c.v.update(dtp_pidx=3,dtp_mcount=0,dtp_q_filter=1); g.targets['dtp_q_3_0']=g.space[0]; return g
def mark(g,ids):
    for s in g.space: s.flags.discard('dtp_marked')
    for i in ids: g.space[i].flags.add('dtp_marked')
    g.player.v['dtp_mcount']=len(ids)
P=lambda ids:{frozenset(('S%d'%a,'S%d'%b)) for a in ids for b in ids if a!=b}
runs=0
for seed in range(60):
    for n in ('dtp_h_link','dtp_h_unlink','dtp_h_star','dtp_h_unstar','dtp_h_near','dtp_h_alone'):
        g=fresh(seed=seed); k=random.randint(2,10 if n=='dtp_h_link' else 19); ids=random.sample(range(40),k); mark(g,ids); before=lanes(g); R0={frozenset(('S0','S%d'%i)) for i in ids if i}
        assert g.press(n); now=lanes(g); v=g.player.v; assert v['dtp_h_res']==1 and g.pushes==1 and g.refresh==1
        want={'dtp_h_link':before|P(ids),'dtp_h_unlink':before-P(ids),'dtp_h_star':before|R0,'dtp_h_unstar':before-R0,'dtp_h_alone':{e for e in before if not e&{'S%d'%i for i in ids}}}.get(n)
        if want is not None: assert now==want,(n,seed)
        else: assert before<now and len(now-before)<=k
        assert v['dtp_h_add']==len(now-before) and v['dtp_h_cut']==len(before-now)
        mark(g,random.sample(range(40),5)); assert g.press('dtp_h_undo'); assert lanes(g)==before,(n,seed,'undo')
        assert not g.press('dtp_h_undo') and not any(f.startswith(('dtp_h_','dtp_hs_','dtp_hu_','dtp_hl_')) for s in g.space for f in s.flags); runs+=1
g=fresh(); before=lanes(g)                                          # limits: the button is closed, and a click that got through changes nothing
for n,k in (('dtp_h_link',1),('dtp_h_link',11),('dtp_h_unlink',1),('dtp_h_unlink',21),('dtp_h_star',0),('dtp_h_star',20),('dtp_h_near',0),('dtp_h_alone',21),('dtp_h_alone',0)):
    mark(g,range(k)); assert not g.press(n,True) and lanes(g)==before and g.player.v['dtp_h_res']==2,(n,k)
mark(g,range(1,21)); assert g.press('dtp_h_alone') and g.press('dtp_h_undo') and lanes(g)==before; mark(g,range(1,20)); assert g.press('dtp_h_star') and g.press('dtp_h_undo') and lanes(g)==before
g.targets.clear(); assert not g.press('dtp_h_star',True) and lanes(g)==before; g.press('dtp_h_c0')
assert g.press('dtp_h_tab_on') and 'dtp_h_hide' in g.player.flags and g.press('dtp_h_tab_off') and 'dtp_h_hide' not in g.player.flags
g.actor=g.root=g.guest; g.guest.v['dtp_h_cmd']=6; mark(g,range(5)); g.run([['country_event','=',[['id','=','dtph.1']]]],[g.guest]); assert lanes(g)==before,'no rights'
for q in ('dtp_toolpack','dtp_toolpack_uiod'):                        # clickable things of the panel do not overlap; everything is inside
    s=rd(D.parent/q/'interface/dtp_planet_editor.gui'); L=[(m[1],*map(int,m.groups()[1:5]),m[0]) for m in re.finditer(r'effectbuttonType=\{name="(dtp_h_\w+)" position=\{x=(-?\d+) y=(-?\d+)\} size=\{x=(\d+) y=(\d+)\}[^\n]*',s)]
    pan=next(z for z in L if z[0]=='dtp_h_panel'); hot=[z for z in L if 'clicksound' in z[5]]; assert len(hot)==9 and s.count('{')==s.count('}')
    for z in L:
        if z is pan or '_tab_' in z[0]: continue
        assert pan[1]<=z[1] and z[1]+z[3]<=pan[1]+pan[3] and pan[2]<=z[2] and z[2]+z[4]<=pan[2]+pan[4],z[0]
    for a in hot:
        for b in hot:
            if a[0]<b[0] and '_tab_' not in a[0]: assert a[1]+a[3]<=b[1] or b[1]+b[3]<=a[1] or a[2]+a[4]<=b[2] or b[2]+b[4]<=a[2],(a[0],b[0])
    assert pan[1]+pan[3]<=-62
print('OK — %d runs of six lane actions with undo, limits, rights, layout in base and UIOD'%runs)
