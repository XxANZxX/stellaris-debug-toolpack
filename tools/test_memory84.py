#!/usr/bin/env python3
"""Offline verification.  No live game or memory measurements.
python3 -B tools/test_memory84.py [path/to/dtp_toolpack] [--baseline path/to/matching_12.8.3.zip]
The ZIP is read in place. The optional comparison checks expanded scripts and GUI states.
"""
from pathlib import Path
import collections as co
import sys,re,zipfile
from memory84 import rd,WIN,ITEM,FX,DEF,spare,checkers,exclusive
from optimize import parse,ser

M=Path(sys.argv[1])if len(sys.argv)>1 and sys.argv[1]!='--baseline' else (Path(__file__).resolve().parents[1]/'dtp_toolpack')
def text(b):return b.decode('utf-8-sig')
def normal(s):
    # Preserve case, comparison operators, list order, duplicates and string literals.
    return ' '.join(re.findall(r'"[^"]*"|[^\s"]+',s))
def defs(data,category):
    seen={}
    for f,b in data.items():
        if not f.startswith('dtp_toolpack/common/'+category+'/'):continue
        for k,t in DEF.findall(text(b)):
            assert k not in seen,k
            seen[k]=normal(t)
    return seen
def gui_forms(a):
    assert re.fullmatch(r'potential = \{ OR = \{ .* \} \} allow = \{ always = yes \} effect = \{ \}',a)
    items=parse(a)
    assert len(items[0][2])==1
    assert len(items[0][2][0][2])>=2
    forms=[]
    for op,eq,val in items[0][2][0][2]:
        assert op=='AND' and eq=='=' and val
        forms.append(ser(val,True))
    return forms
def rectangle(p):
    x,y,w,h=map(int,p.group(2,3,4,5))
    return (x,y,x+w,y+h)
def eligible(a):
    k=re.fullmatch(r'potential = \{ (.*) \} allow = \{ always = yes \} effect = \{ \}',a)
    return k[1] if k else None
def input_files(d):
    return {str(p.relative_to(d.parent).as_posix()):p.read_bytes() for mod in (d,d.parent/'dtp_toolpack_uiod')
      for folder in ('common','events','gfx','interface','localisation') for p in (mod/folder).rglob('*')if p.is_file()}
def inspect(now):
    tt=defs(now,'scripted_triggers');bb=defs(now,'button_effects')
    guard=checkers(tt)
    total=checks=0
    widgets=[(n,t)for n,t in bb.items() if n.startswith('dtp_ram_')]
    assert widgets
    for name,body in widgets:
        rows=gui_forms(body)
        reqs=[guard(v)for v in rows]
        assert all(reqs)
        for i,r in enumerate(reqs):
            assert all(exclusive(r,s)for s in reqs[:i]),name
            # A row's required slot/page can match exactly that row of the OR.
            assert [j for j,s in enumerate(reqs)if all(r.get(k)==n for k,n in s.items())]==[i]
            checks+=1
    for f in ('dtp_editor_windows.gui','dtp_planet_windows.gui'):
        g=text(now['dtp_toolpack/interface/'+f])
        for line in g.splitlines():
            if 'effect="dtp_ram_' not in line:continue
            n=FX.search(line)[1]
            assert n in bb and 'shortcut' not in line and 'tooltipText' not in line and 'clicksound' not in line
            sprite=ITEM.search(line)[6]
            assert (sprite in ('GFX_dtp_sg','GFX_dtp_sr','GFX_dtp_sy') and 'alwaysTransparent=yes' in line) or sprite=='GFX_dtp_label'
            total+=1
    for k in ('dtp_mem_remove','dtp_mem_force','dtp_mem_permanent'):assert tt[k].startswith('optimize_memory ')
    print('OK —',total,'passive layers,',len(widgets),'shared definitions,',checks,'disjoint page or seat conditions')
def verify_layers(prior,current,oldbuttons,buttons,tt):
    assert WIN.sub('',prior)==WIN.sub('',current)
    before=WIN.findall(prior);after=WIN.findall(current)
    assert [w for w,s in before]==[w for w,s in after]
    painted=original=crossed=0
    guard=checkers(tt)
    for (name,t),(_,v) in zip(before,after):
        # Anything outside the list of effectbuttonType lines must remain identical.
        assert [x for x in t.splitlines() if not ITEM.search(x)]==[x for x in v.splitlines()if not ITEM.search(x)]
        old=[x for x in t.splitlines()if ITEM.search(x)]
        new=[x for x in v.splitlines()if ITEM.search(x)]
        src=co.defaultdict(list);req=[];boxes=[]
        for i,line in enumerate(old):
            key=FX.search(line)[1];body=oldbuttons[key];pot=eligible(body)
            if pot is not None:src[spare(line),pot].append(i)
            boxes.append(rectangle(ITEM.search(line)))
            req.append(guard(body.split('potential = { ',1)[-1].split(' } allow = ',1)[0])if body.startswith('potential = { ')and ' } allow = ' in body else {})
        newpos={};joined=set();exact=co.defaultdict(list)
        for i,line in enumerate(old):exact[line].append(i)
        for j,line in enumerate(new):
            k=FX.search(line)[1]
            if not k.startswith('dtp_ram_'):
                i=exact[line].pop(0);assert i not in newpos;newpos[i]=j
                continue
            candidates=[]
            for pat in gui_forms(buttons[k]):
                # Same complete original visibility expression and all rendering attributes.
                possible=src[spare(line),pat]
                assert len(possible)==1,(name,k,pat,possible)
                i=possible[0]
                assert i not in newpos and all(exclusive(req[i],req[n])for n in candidates)
                candidates.append(i);newpos[i]=j;joined.add(i)
            assert ITEM.search(line)[1] in {ITEM.search(old[i])[1]for i in candidates}
            painted+=1
        assert set(newpos)==set(range(len(old)))
        ordinary=[newpos[i]for i in range(len(old))if i not in joined]
        assert ordinary==sorted(ordinary)
        # Independent check of all changed z-order pairs with intersecting rectangles.
        for i in joined:
            x,y,r,b=boxes[i];now=newpos[i]
            for j,(xx,yy,rr,bb)in enumerate(boxes):
                if j==i or x>=rr or y>=bb or r<=xx or b<=yy:continue
                if (i-j)*(now-newpos[j])>0:continue
                assert exclusive(req[i],req[j]),(name,i,j)
                crossed+=1
        original+=len(old)
    return original,painted,crossed

def compare(now,z):
    old={n:z.read(n)for n in z.namelist()if not n.endswith('/') and re.match(r'dtp_toolpack(?:_uiod)?/(common|events|gfx|interface|localisation)/',n)}
    assert b'version="12.8.3"' in z.read('dtp_toolpack/descriptor.mod')
    tr=defs(now,'scripted_triggers');t0=defs(old,'scripted_triggers')
    b=defs(now,'button_effects');b0=defs(old,'button_effects')
    removed=t0.keys()-tr.keys()
    private={k for k in removed if not k.startswith('dz')}
    assert private and all(re.fullmatch(r'dx[a-z0-9]{5}|dtp_(?:p?ok)_\w+',n)for n in private)
    expanded={};children=co.Counter()
    for k,v in t0.items():
        if k in private:continue
        q=re.fullmatch(r'(optimize_memory AND = \{ exists = event_target:(\w+) event_target:\2 = \{ )(\w+) = yes( \} \})',v)
        if q and q[3]in private:
            children[q[3]]+=1
            v=q[1]+t0[q[3]].removeprefix('optimize_memory ')+q[4]
        expanded[k]=v
    assert children==co.Counter({k:1 for k in private})
    # Any consolidated name must refer to the identical whole predicate.
    lookup={v:k for k,v in tr.items()if k.startswith('dz')}
    alias={k:lookup[expanded[k]] for k in removed-private}
    def canonical(v):
        return re.sub(r'\bdz[a-z0-9]{6}\b(?= = (?:yes|no)\b)',lambda q:alias.get(q[0],q[0]),v)
    def inline(v):
        return re.sub(r'\b(dtp_mg_\d+|dz[a-z0-9]{6}) = yes\b',lambda a:tr[a[1]].removeprefix('optimize_memory ') if (a[1].startswith('dtp_mg_') or tr[a[1]].startswith('optimize_memory from = { check_variable = { which = dtp_pidx value = ')) else a[0],v)
    for k,v in expanded.items():
        assert inline(canonical(v))==inline(tr[alias.get(k,k)]),k
    assert {k for k in tr.keys()-t0.keys() if not k.startswith('dtp_mg_')}=={'dtp_mem_remove','dtp_mem_force','dtp_mem_permanent'}
    before={n:canonical(v)for n,v in b0.items()}
    for n,v in before.items():
        if n not in b:assert eligible(v)and n.startswith('dq')
        else:assert inline(v)==inline(b[n]),n
    assert all(n.startswith('dtp_ram_')for n in b.keys()-b0.keys())
    actions={k for k,v in b.items() if not re.search(r'\beffect = \{ \}$',v)}
    assert actions=={k for k,v in b0.items()if not re.search(r'\beffect = \{ \}$',v)}
    print('OK —',len(actions),'unchanged actionable definitions,',len(children),'single-use predicates in the same scope,',len(alias),'identical aliases')
    summary=co.Counter();graphics=events=loc=0
    def open_limit(s):
        def replace(m):
            name=m[1]
            if name not in tr:return m[0]
            return 'limit = { '+tr[name].removeprefix('optimize_memory ')+' }'
        return re.sub(r'limit = \{ (\w+) = yes \}',replace,s)
    for f in old.keys()|now.keys():
        if f.startswith(('dtp_toolpack/common/button_effects/','dtp_toolpack/common/scripted_triggers/')):continue
        assert f in old and f in now,f
        if f.endswith(('/dtp_editor_windows.gui','/dtp_planet_windows.gui')):
            a,c,r=verify_layers(text(old[f]),text(now[f]),before,b,tr)
            summary.update(dict(layers=a,groups=c,pairs=r))
        elif '/localisation/' in f:
            assert old[f].replace(b'12.8.3',b'12.8.4')==now[f],f
            loc+=1
        elif '/dtp_dispatch_' in f:
            assert open_limit(canonical(normal(text(old[f]))))==open_limit(normal(text(now[f]))),f
            events+=1
        else:
            assert old[f]==now[f],f
            if f.endswith('.dds'):graphics+=1
    print('OK — expanded',summary['groups'],'groups to recover all',summary['layers'],'original editor layers. Verified',summary['pairs'],'overlapping order cases')
    print('OK — full comparison of',events,'dispatch files after expanding guards,',graphics,'DDS and',loc,'localisation files. All other runtime files unchanged.')
if __name__=='__main__':
    data=input_files(M)
    inspect(data)
    if '--baseline' in sys.argv:
        with zipfile.ZipFile(sys.argv[sys.argv.index('--baseline')+1])as z:compare(data,z)

