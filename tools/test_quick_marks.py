#!/usr/bin/env python3
"""Offline regression harness for Quick Marks. Runs generated scripts in a small model.
Not a Stellaris runtime. Engine UI, input routing, actual POI rendering, logs and network
delivery still need an in-game check. Run with python3 -B tools/test_quick_marks.py [mod]."""
from pathlib import Path
import sys, re, operator
from itertools import combinations
M=Path(sys.argv[1]) if len(sys.argv)>1 else (Path(__file__).resolve().parents[1]/'dtp_toolpack')
sys.path.insert(0,str(Path(__file__).resolve().parent))
from optimize import parse
def rd(p):return p.read_text(encoding="utf-8-sig")
def obj(tree):return {k:v for k,o,v in tree if k is not None}
def defs(path):return obj(parse(rd(path)))
F=defs(M/'common/scripted_effects/dtp_quick_marks.txt')
T=defs(M/'common/scripted_triggers/dtp_quick_marks.txt')
B={}
for p in (M/'common/button_effects').glob('dtp_quick*.txt'): B.update(defs(p))
event=obj(defs(M/'events/dtp_quick_marks.txt')['country_event'])
for p in (M/'common/scripted_effects').glob('dtp_scripted_effects*.txt'):
    for match in re.finditer(r'(?ms)^(dxgtkrc|dtp_v_new_seat|dtp_disarm|dxxohrp|dxt1mbj|dxbwigi|dxaa0zv|dtp_mlist|dxt7ub1|dxi5lic|dx8ptj4|dxiknko|dxkxxdc) = \{.*?^\}',rd(p)):
        F.update(obj(parse(match[0])))
for p in (M/'common/scripted_triggers').glob('dtp_scripted_triggers*.txt'):
    for match in re.finditer(r'(?ms)^(dw5oryqj|dz3tlmsn|dzbqh3e0) = \{.*?^\}',rd(p)): T.update(obj(parse(match[0])))
assert event['id']=='dtpq.1'
cmp={'=':operator.eq,'>':operator.gt,'<':operator.lt,'>=':operator.ge,'<=':operator.le,'!=':operator.ne}
class Entity:
    def __init__(self,id,kind='country'):
        self.id,self.kind=id,kind
        self.v={};self.flags=set();self.links={};self.neighbors=[];self.pois={};self.chains=set();self.megas=[]
    def __repr__(self):return self.id
def country(id):return Entity(id)
def sub(data,p):
    if isinstance(data,list):return [[sub(k,p),op,sub(v,p)] for k,op,v in data]
    if data is None or '$' not in data:return data
    for a,b in p.items():data=data.replace('$'+a+'$',b)
    assert '$' not in data
    return data
def body(name,value,D):return sub(D[name],obj(value)) if isinstance(value,list) else D[name]
class Model:
    def __init__(self,n=120):
        self.player=country('Host'); self.player.flags.add('dtp_host')
        self.assistant=country('Admin'); self.assistant.flags.add('dtp_perm_planet')
        self.guest=country('Guest')
        self.users=[self.player,self.assistant,self.guest]
        self.space=[Entity('S'+str(i),'system') for i in range(n)]
        for i,s in enumerate(self.space):
            if i%3!=2:s.links['owner']=self.users[i%3]
            s.links['star']=Entity('Star'+str(i),'planet')
            s.links['star'].links['solar_system']=s
            s.neighbors=[self.space[j] for j in (i-1,i+1) if 0<=j<n]
        for j,c in enumerate(self.users):
            c.links['capital_scope']=self.space[j].links['star']
        self.space[0].neighbors=self.space[1:14]
        self.targets={};self.globalflags=set();self.local={}
        self.actor=self.root=self.player
        self.steps=0
    def scope(self,k,path):
        if k=='root':return self.root
        if k=='from':return self.actor
        if k=='prev':return path[-2]
        if k=='this':return path[-1]
        if k.startswith('event_target:'):
            key=k.split(':')[1];return self.local.get(key,self.targets.get(key))
        return path[-1].links.get(k)
    def val(self,v,path):
        if v.lstrip('-').isdigit():return int(v)
        if '.' in v:
            prefix,v=v.split('.');return self.scope(prefix,path).v[v]
        return path[-1].v[v]
    def test(self,nodes,path):
        return all(self.pred(k,v,path) for k,op,v in nodes)
    def pred(self,k,v,path):
        x=path[-1]
        if k is None or k in ('success_text','fail_text'):return True
        if k in T:return self.test(body(k,v,T),path)
        if k=='OR':return any(self.pred(a,b,path) for a,op,b in v)
        if k=='NOT':
            assert len(v)==1,(k,v)
            return not self.test(v,path)
        if k in ('AND','custom_tooltip'):return self.test(v,path)
        if k=='always':return v=='yes'
        if k=='is_ai':return v=='no'
        if k=='has_global_flag':return v in self.globalflags
        if k=='is_scope_type':return x.kind==v
        if k=='is_same_value':return self.scope(v,path) is x
        if k=='exists':return self.scope(v,path) is not None
        if k=='is_variable_set':return v in x.v
        if k=='has_event_chain':return v in x.chains
        if k=='has_point_of_interest':return obj(v)['poi'] in x.pois
        if k=='any_system_megastructure':return bool(x.megas)
        if k=='is_megastructure_type':return x.kind==v
        if k=='dxvgich':return bool(x.flags & {'dtp_host','dtp_perm_planet'})
        if k in ('has_country_flag','has_star_flag'):return v in x.flags
        if k=='check_variable':
            d=obj(v);op=next(o for a,o,b in v if a=='value')
            return cmp[op](x.v.get(d['which'],0),self.val(d['value'],path))
        if k.startswith('event_target:') or k in ('from','prev','root','owner','solar_system','capital_scope','star','this'):
            nxt=self.scope(k,path)
            assert nxt is not None,('Invalid condition scope',k,x)
            return self.test(v,path+[nxt])
        raise AssertionError(('unknown trigger',k,v))
    def run(self,nodes,path):
        x=path[-1];when=None
        for k,op,v in nodes:
            if k is None or k in ('limit','log'):continue
            if k=='if':when=False
            elif k not in ('else_if','else'):when=None
            if k in ('if','else_if','else'):
                assert when is not None,('orphan branch',k)
                if not when and (k=='else' or self.test(obj(v)['limit'],path)):
                    self.run(v,path);when=True
            elif k in F:self.run(body(k,v,F),path)
            elif k=='hidden_effect':self.run(v,path)
            elif k in ('set_variable','change_variable','subtract_variable','multiply_variable','divide_variable'):
                d=obj(v);key=d['which'];q=self.val(d['value'],path)
                if k=='set_variable':x.v[key]=q
                elif k=='change_variable':x.v[key]+=q
                elif k=='subtract_variable':x.v[key]-=q
                elif k=='divide_variable':x.v[key]/=q
                else:x.v[key]*=q
            elif k in ('floor_variable','ceiling_variable'):
                import math
                x.v[v]=(math.floor if k=='floor_variable' else math.ceil)(x.v[v])
            elif k=='set_global_flag':self.globalflags.add(v)
            elif k=='remove_global_flag':self.globalflags.discard(v)
            elif k in ('set_country_flag','set_star_flag'):x.flags.add(v)
            elif k in ('remove_country_flag','remove_star_flag'):x.flags.discard(v)
            elif k=='save_global_event_target_as':self.targets[v]=x
            elif k=='save_event_target_as':self.local[v]=x
            elif k=='clear_global_event_target':self.targets.pop(v,None)
            elif k.startswith('every_'):
                items={'every_system':self.space,'every_neighbor_system':x.neighbors,'every_country':self.users,'every_system_megastructure':x.megas,'every_fleet_in_system':[]}[k]
                for n in list(items):
                    if self.test(obj(v).get('limit',[]),path+[n]):self.run(v,path+[n])
            elif k=='country_event':
                assert obj(v)['id']=='dtpq.1'
                state=(self.actor,self.root,self.local)
                self.actor=self.root;self.root=x;self.local={}
                if self.test(event['trigger'],[x]): self.run(event['immediate'],[x])
                self.actor,self.root,self.local=state
            elif k=='dtp_vsync':
                # Other editor windows are closed in these scenarios.
                pass
            elif k=='begin_event_chain':x.chains.add(obj(v)['event_chain'])
            elif k=='end_event_chain':x.chains.discard(v)
            elif k=='remove_point_of_interest':x.pois.pop(v,None)
            elif k=='create_point_of_interest':
                d=obj(v);assert d['event_chain'] in x.chains
                loc=self.scope(d['location'],path);assert loc and loc.kind=='system'
                x.pois[d['id']]=loc
            elif k=='spawn_megastructure':
                d=obj(v); assert self.scope(d['planet'],path) is x.links['star']
                x.megas.append(Entity('marker',d['type']))
            elif k=='remove_megastructure':path[-2].megas.remove(x)
            else:
                nxt=self.scope(k,path)
                assert nxt is not None,('unknown effect/scope',k,x)
                self.run(v,path+[nxt])
    def state(self,name,c=None,x=None):
        c=c or self.player;x=x or c;self.actor=c;self.root=x;self.local={}
        return self.test(obj(B['dtp_q_'+name])['potential'],[x])
    def click(self,name,c=None,x=None,active=True,forced=False):
        c=c or self.player;x=x or c
        d=obj(B['dtp_q_'+name])
        ok=self.state(name,c,x) and self.test(d['allow'],[x])
        if not forced:assert ok==active,(name,ok,active,c.v)
        if ok or forced:
            self.run(d['effect'],[x])
            self.steps+=1
            assert not any(t.startswith('dtp_q_new_') or t in ('dtp_q_pick','dtp_q_empire') for t in self.targets)
    def variant(self,prefix,c=None):
        a=[n[6:] for n in B if n.startswith('dtp_q_'+prefix) and self.state(n[6:],c)]
        assert len(a)==1,(prefix,a)
        return a[0]
    def hit(self,prefix,c=None,**kw):self.click(self.variant(prefix,c),c,**kw)
    def slots(self,c=None):
        c=c or self.player
        return [self.targets.get('dtp_q_%d_%d'%(c.v['dtp_pidx'],r)) for r in range(10)]
    def marks(self):return [s for s in self.space if 'dtp_marked' in s.flags]
    def status(self,marks):
        actual=self.marks()
        assert set(actual)==set(marks),(actual,marks)
        for a in self.users:
            if a.flags.intersection({'dtp_perm_planet','dtp_host'}):
                assert a.v.get('dtp_mcount',0)==len(actual)
                assert list(a.pois.values())==([] if 'dtp_poi_off' in a.flags else actual[:30])
        for s in self.space:
            assert len(s.megas)==int(s in actual and 'dtp_starhide' not in self.globalflags)
        assert not self.globalflags.intersection({'dtp_q_dirty'})

def suite():
    g=Model(137);s=g.space;h,a,u=g.users
    g.click('shortcut',u,active=False)
    g.click('shortcut',u,forced=True)
    assert 'dtp_q_open' not in u.flags
    g.click('launch0')
    assert g.slots()==s[:10];g.status([])
    g.hit('r1_2_');g.status([s[2]])
    g.click('hot2');g.status([])
    g.click('hot0');g.status([s[0]])
    g.hit('add_h');g.status(s[:10])
    g.hit('remove_h');g.status([s[0]])
    g.hit('undo_h');g.status(s[:10])
    g.hit('next_h'); assert g.slots()==[s[0]]+s[10:14]+[None]*5
    g.hit('next_h',active=False)
    g.click('near2')
    assert g.slots()[:3]==[s[11],s[10],s[12]]
    g.click('back');assert g.slots()==[s[0]]+s[10:14]+[None]*5
    g.click('home')
    g.click('hot3');g.status(s[:3]+s[4:10])
    g.hit('add_h');g.status(s[:10])
    g.hit('undo_h');g.status(s[:3]+s[4:10])
    g.hit('tab2_');assert g.slots()[1:]==s[0::3][:9]
    g.targets['dtp_tc_1']=a
    g.hit('tab3_');assert g.slots()[1:]==s[1::3][:9]
    g.hit('tab4_');assert g.slots()[1:]==s[2::3][:9]
    g.hit('tab5_');assert g.slots()[1:]==s[:9]
    g.root=s[0];g.actor=h
    assert [i for i in range(10) if g.test(T['dtp_q_hint_'+str(i)],[s[0]])]==[0]
    g.hit('fastnext_h');assert g.slots()[1:]==s[90:99]
    g.hit('fastprev_h');assert g.slots()[1:]==s[:9]
    g.hit('fastprev_h',active=False)
    seen=set(g.marks())
    for i in range(5):
        g.hit('add_h');seen.update(s[9*i:9*i+9]);g.status(list(seen))
        g.hit('next_h')
    g.hit('tab6_');g.hit('r1_1_');g.hit('r1_3_')
    assert g.slots()[1:]==s[:9]
    g.hit('next_h');assert g.slots()[1:]==s[9:18]
    g.hit('remove_h');g.hit('next_h')
    assert g.slots()[1:]==s[18:27];g.hit('undo_h')
    g.status([x for x in s[:45] if x not in (s[0],s[2])])
    g.click('advanced');assert 'dtp_open' in h.flags and h.v['dtp_tab']==1
    assert 'dtp_q_open' not in h.flags
    g.click('full');assert h.v['dtp_q_filter']==6 and 'dtp_open' not in h.flags
    g.click('close');g.click('hot1',active=False)
    g.click('shortcut')
    for kind in ('planet','fleet','starbase'):
        o=Entity('Obj',kind);o.links['solar_system']=s[48]
        g.click('ctx_'+kind,x=o);assert g.slots()[:3]==[s[48],s[47],s[49]]
    g.click('ctx_planet',x=o,active=False)
    g.click('ctx_fleet',x=Entity('InTransit','fleet'),active=False)
    assert not g.state('ctx_fleet',u,o)
    g.click('hot1');assert 'dtp_q_undo' in h.flags
    a.flags.add('dtp_poi_off')
    g.click('launch0',a);g.hit('tab4_',a)
    assert g.slots(a)[1:]==s[2::3][:9] and g.slots()[:3]==[s[48],s[47],s[49]]
    h.flags.add('dtp_arm_m_tr')
    g.click('hot2',a)
    assert 'dtp_q_undo' not in h.flags and 'dtp_arm_m_tr' not in h.flags
    assert 'dtp_q_undo' in a.flags and 'dtp_marked' not in s[5].flags
    g.hit('undo_h',a);assert 'dtp_marked' in s[5].flags
    g.status(g.marks())
    # Check hotkeys against the real map tooltip triggers, including a different player.
    for c in (h,a,u):
        g.actor=c
        for star in s:
            g.root=star
            keys=[i for i in range(10) if g.test(T['dtp_q_hint_'+str(i)],[star])]
            assert keys==([] if c==u else [k for k,q in enumerate(g.slots(c)) if q is star][:1])
    a.flags.remove('dtp_perm_planet');before=g.marks()
    g.click('hot1',a,active=False);g.click('hot1',a,forced=True);assert g.marks()==before
    g.actor=g.root=h;g.local={}
    g.click('hot0')
    assert 'dtp_q_undo' in h.flags
    g.run(F['dxt1mbj'],[h,s[-1]]);g.run(F['dxt7ub1'],[h])
    assert 'dtp_q_undo' not in h.flags
    g.status(g.marks())
    print('OK — filters, object windows, paging, undo, bulk edits, 30 POIs, access checks, map hints, shared marks and independent cursors.',g.steps,'commands')
    # No capital and no neighbors. Public labels disabled.
    z=Model(10);z.globalflags.add('dtp_starhide');z.player.links.clear()
    z.click('shortcut');assert z.player.v['dtp_q_filter']==5
    z.click('home',active=False);z.click('hot0',active=False)
    z.hit('next_h');z.hit('add_h');z.status([z.space[-1]])
    z.hit('tab6_');z.hit('remove_h');z.status([])
    z.hit('range_h');assert z.state('empty6') and not z.state('hot1')
    z.hit('undo_h');z.status([z.space[-1]])
    z.hit('tab5_');z.space[0].neighbors=[];z.click('near1')
    assert z.state('empty1') and z.slots()[0]==z.space[0]
    z.click('hot0');z.status([z.space[0],z.space[-1]])
    print('OK — no capital, isolated system, empty page, hidden public labels.')
    g=Model(1000);g.click('shortcut');g.hit('tab5_')
    got=[]
    while True:
        got.extend(x for x in g.slots()[1:] if x)
        if g.player.v['dtp_q_more']<=0:break
        g.hit('next_h')
    assert got==g.space and g.slots()[1]==g.space[-1] and not g.slots()[2]
    g.hit('next_h',active=False)
    g.click('hot1');g.status([g.space[-1]])
    print('OK — 1,000 systems across 112 pages, no skipped or duplicated systems.')

def elements(guifile):
    items=[]
    for line in rd(guifile).splitlines():
        if line.startswith('effectbuttonType={name="dtp_q_') or line.startswith(('effectbuttonType={name="dqbz4tk4"','effectbuttonType={name="dq5sot7q"')):
            e=obj(parse(line)[0][2])
            d={k:v.strip('"') for k,v in e.items() if isinstance(v,str)}
            d['x'],d['y']=[int(v) for v in obj(e['position']).values()]
            d['w'],d['h']=[int(v) for v in obj(e['size']).values()]
            items.append(d)
    return items

def geometry():
    g=Model(60);g.click('shortcut');h=g.player
    layout=elements(M/'interface/dtp_planet_editor.gui')
    patch=M.parent/'dtp_toolpack_uiod'
    versions=[M]+([patch] if (patch/'interface').is_dir() else [])
    ref=set()
    gui_keys=set()
    for mod in versions:
        assert elements(mod/'interface/dtp_planet_editor.gui')==layout
        for kind in ('planet','fleet','starbase'):
            path=mod/'interface'/f'{kind}_view.gui'
            ctx=elements(path)
            assert len(ctx)==1 and ctx[0]['shortcut']=='alt+n'
            assert len(re.findall(r'shortcut="alt\+m"',rd(path)))==2
        for path in (mod/'interface').glob('*.gui'):
            text=rd(path)
            ref.update(re.findall(r'effect="(dtp_q_\w+)"',text))
            gui_keys.update(re.findall(r'(?:tooltipText|buttonText)="(dtp_q_\w+)"',text))
    assert ref==set(B), (ref^set(B))
    assert len({q['name'] for q in layout})==len(layout)
    sprites=set(re.findall(r'name\s*=\s*"(GFX_\w+)"',rd(M/'interface/dtp_toolpack.gfx')))
    assert not {q['quadTextureSprite'] for q in layout}-sprites
    ids=set(re.findall(r'(?:success_text|fail_text)\s*=\s*(dtp_q_\w+)',rd(M/'common/system_tooltips/dtp_system_tooltips.txt')+'\n'+'\n'.join(rd(p) for p in (M/'common/button_effects').glob('dtp_quick*.txt'))))
    for folder in (M/'localisation').iterdir():
        if not folder.is_dir():continue
        path=folder/('dtp_quick_marks_l_'+folder.name+'.yml')
        assert path.read_bytes().startswith(b'\xef\xbb\xbf')
        text=rd(path)
        assert text.splitlines()[0]=='l_'+folder.name+':'
        keys=re.findall(r'^ (\w+):0 "(.*)"$',text,re.M)
        assert len(keys)==len(dict(keys))==len(text.splitlines())-1
        assert set(dict(keys))==gui_keys|ids,(folder,set(dict(keys))^(gui_keys|ids))
        for key,value in keys:assert value.count('§')==2*value.count('§!'),(key,value)
    for i in range(0,14):
        s=g.space
        s[0].neighbors=s[1:1+i];g.click('home')
        if i%2:g.click('hot1')
        shown=[e for e in layout if e['effect'].startswith('dtp_q_') and g.state(e['effect'][6:])]
        panels=[e for e in shown if e['name'].startswith('dtp_q_panel_h')]
        assert len(panels)==1
        panel=panels[0]
        assert panel['h']==322+36*(max(2,min(9,i))-2)
        keys=[q['shortcut'] for q in shown if 'shortcut' in q]
        assert sorted(keys)==sorted(['alt+k']+[f'alt+{r}' for r in range(min(i,9)+1)])
        controls=[]
        for el in shown:
            if el['y']<56 or el is panel:continue
            assert panel['x']==-62 and panel['w']==420 and panel['x']<=el['x'] and el['x']+el['w']<=panel['x']+panel['w'] and el['y']+el['h']<=panel['y']+panel['h'],el
            if el['w']>2 and el.get('alwaysTransparent')!='yes':controls.append(el)
        for a,b in combinations(controls,2):
            ox=min(a['x']+a['w'],b['x']+b['w'])-max(a['x'],b['x'])
            oy=min(a['y']+a['h'],b['y']+b['h'])-max(a['y'],b['y'])
            assert ox<=0 or oy<=0,(a,b,ox,oy)
        assert len([e for e in shown if re.match(r'dtp_q_r\d+_',e['name'])])==min(9,i)+1
        for e in shown:
            if e['name'].startswith('dtp_q_no_undo'):assert not g.test(obj(B[e['effect']])['allow'],[h])
    g=Model(24)
    g.users.extend([country(str(i)) for i in range(13)])
    for i,c in enumerate(g.users):
        c.flags.add('dtp_perm_planet')
        g.click('ctx_planet',c,g.space[i].links['star']);assert c.v['dtp_pidx']==i+1
        assert g.slots(c)[0] is g.space[i]
        g.click('hot0',c)
    g.status(g.space[:16])
    assert [g.slots(c)[0] for c in g.users]==g.space[:16]
    print('OK — 16 cursors, all panel heights, independent shortcut bindings, object strips, sprites and all localisation keys.',len(versions),'GUI version(s).')

def depth_check():
    bodies={}
    for p in (M/'common/scripted_effects').glob('*.txt'):
        text=re.sub(r'#[^\n]*','',rd(p))
        bodies.update(re.findall(r'(?ms)^(\w+)\s*=\s*\{(.*?)^\}',text))
    def depth(k,prev=()):
        assert k not in prev
        children=set(re.findall(r'(?<![:\w])(\w+)\s*=\s*(?:yes|\{)',bodies[k]))&bodies.keys()
        return 1+max([depth(c,prev+(k,)) for c in children] or [0])
    result=max((depth(k),k) for k in bodies)
    assert result[0]<=4,result
    print('OK — maximum depth of static scripted-effect calls:',result[0])
if __name__=='__main__':
    suite()
    geometry()
    depth_check()

