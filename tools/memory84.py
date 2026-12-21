#!/usr/bin/env python3
"""DTP 12.8.4. Lossless structural pass after active83.py, on fresh copies only.
Run python3 -B tools/memory84.py dtp_toolpack [dtp_toolpack_uiod].
No custom game commands, new events, flags, save slots or polling.
"""
from pathlib import Path
import collections as co
import sys,re,heapq,json
from functools import lru_cache
from optimize import parse,ser

OLD='12.8.3'
NEW='12.8.4'
DEF=re.compile(r'(?ms)^(\w+) = \{(.*?)^\}')
ITEM=re.compile(r'effectbuttonType=\{name="(\w+)" position=\{x=(-?\d+) y=(-?\d+)\} size=\{x=(\d+) y=(\d+)\} quadTextureSprite="(\w+)"')
FX=re.compile(r'\beffect="(\w+)"')
WIN=re.compile(r'(?ms)name = "(dtp_(?:pe|ed)_win_\d+)"(.*?)(?=name = "dtp_(?:pe|ed)_win_|\Z)')
PASS=re.compile(r'^potential = \{ (.*) \} allow = \{ always = yes \} effect = \{ \}$')
def rd(p):return p.read_text(encoding='utf-8-sig')
def write(p,t):
    if p.exists() and rd(p)==t:return
    bom=p.is_file() and p.read_bytes()[:3]==b'\xef\xbb\xbf'
    p.write_text(t,encoding='utf-8-sig' if bom else 'utf8',newline='\n')
def norm(v):return ' '.join(v.split())
def blocks(d):return {k:b for f in d.values() for k,b in DEF.findall(f)}
def files(m,folder):
    return {f:rd(f)for f in sorted((m/'common'/folder).glob('*.txt'))}
def buttons(m):return files(m,'button_effects')
def triggers(m):return files(m,'scripted_triggers')
def conditions(t):
    return {k:norm(v)for k,v in blocks(t).items()}
def spare(line):
    return re.sub(r'\b(?:name|effect)="\w+"','',line)
def exclusive(a,b):
    return any(k in b and v!=b[k]for k,v in a.items())

def checkers(tr):
    """Infer only necessary conditions at the top level, and only on FROM.
    An OR, a negation, a different scope or an unknown test cannot prove exclusion."""
    @lru_cache(None)
    def guard(test):
        out={}
        def visit(nodes,at_from=False):
            for k,op,v in nodes:
                if op!='=':continue
                if k=='AND' and isinstance(v,list):visit(v,at_from)
                elif not at_from and k=='from' and isinstance(v,list):visit(v,True)
                elif at_from and k=='check_variable' and isinstance(v,list):
                    if len(v)==2 and v[0][0:2]==['which','='] and v[1][0:2]==['value','='] and v[1][2].isdigit():
                        key=v[0][2]
                        if key in ['dtp_pidx','dtp_edpg','dtp_edcat','dtp_edtab','dtp_pepg','dtp_pecat','dtp_petab']:
                            value=int(v[1][2])
                            assert key not in out or out[key]==value
                            out[key]=value
                elif not at_from and k in tr and v=='yes' and k.startswith('dz'):
                    visit(parse(tr[k]))
        visit(parse(test))
        return out
    return guard

class Layer:
    def __init__(self,line,b,guard):
        a=ITEM.search(line)
        self.name=a[1];self.line=line;self.fx=FX.search(line)[1]
        x,y,w,h=map(int,a.group(2,3,4,5))
        self.box=x,y,x+w,y+h
        self.sprite=a[6]
        body=b[self.fx]
        simple=PASS.fullmatch(body)
        self.pot=simple[1] if simple else body.split('potential = { ',1)[-1].split(' } allow = ',1)[0]
        self.req=guard(self.pot) if body.startswith('potential = { ')and ' } allow = ' in body else {}
        self.ok=bool(simple and self.req and self.fx.startswith('dq') and self.name.startswith('dq')
                     and 'tooltip' not in line.lower() and 'shortcut' not in line and 'clicksound' not in line and (
                (self.sprite in ['GFX_dtp_sg','GFX_dtp_sr','GFX_dtp_sy'] and 'alwaysTransparent=yes' in line and 'buttonText' not in line)
                 or (self.sprite=='GFX_dtp_label' and 'buttonText=' in line and 'dtp_pidx' in self.req)))
    def intersects(self,other):
        x,y,u,v=self.box;a,b,c,d=other.box
        return x<c and a<u and b<v and y<d

def overlaps(layers):
    # Only partially overlapping rectangles in the same window constrain z-order.
    grid=co.defaultdict(list)
    for i,a in enumerate(layers):
        x,y,u,v=a.box
        seen=set()
        for tx in range(x//96,(u-1)//96+1):
            for ty in range(y//48,(v-1)//48+1):
                cell=grid[tx,ty]
                for j in cell:
                    if j in seen:continue
                    seen.add(j)
                    b=layers[j]
                    if (a.ok or b.ok) and a.intersects(b) and not exclusive(a.req,b.req):yield(j,i)
                cell.append(i)

def order(layers):
    # Nodes are identical visual layers ORed across mutually exclusive states.
    # Preserve the order of every potentially co-visible overlapping pair.
    candidates=co.defaultdict(list)
    for i,a in enumerate(layers):
        if a.ok:candidates[spare(a.line)].append(i)
    groups=[g for g in candidates.values() if len(g)>1 and all(exclusive(layers[i].req,layers[j].req)
        for t,i in enumerate(g)for j in g[:t])]
    pairs=list(overlaps(layers))
    while groups:
        root=list(range(len(layers)));members={}
        for g in groups:
            members[g[0]]=g
            for i in g:root[i]=g[0]
        plain=[i for i in range(len(layers)) if root[i] not in members]
        edges=co.defaultdict(set)
        for a,b in zip(plain,plain[1:]):edges[a].add(b)
        for a,b in pairs:
            i,j=root[a],root[b]
            assert i!=j
            edges[i].add(j)
        indeg=co.Counter(i for s in edges.values()for i in s)
        ready=sorted(set(root)-set(indeg))
        out=[]
        while ready:
            i=heapq.heappop(ready);out.append(members.get(i,[i]))
            for j in edges[i]:
                indeg[j]-=1
                if not indeg[j]:heapq.heappush(ready,j)
        if len(out)==len(set(root)):
            positions={v:i for i,g in enumerate(out)for v in g}
            assert all(positions[i]<positions[j] for i,j in pairs)
            return out
        # A cycle would mean an incompatible draw order. Do not merge those groups.
        groups=[g for g in groups if not indeg[g[0]]]
    return [[i]for i in range(len(layers))]

def combine(m,b,tr):
    guard=checkers(tr)
    stats=co.Counter()
    codes={};generated={};old=set();plan=[]
    def combined(g):
        # Same cell on different pages. Keep every original test, including
        # the scope, has-tech checks, permission checks and the target guard.
        tests=tuple(a.pot for a in g)
        if tests in codes:return codes[tests]
        k='dtp_ram_%04d'%(len(codes)+1)
        assert k not in b
        codes[tests]=k
        expr='\n            '.join('AND = { '+a+' }'for a in tests)
        generated[k]=(k+' = {\n    potential = {\n        OR = {\n            '+expr+
            '\n        }\n    }\n    allow = { always = yes }\n    effect = { }\n}\n')
        return k
    for p in (m/'interface/dtp_editor_windows.gui',m/'interface/dtp_planet_windows.gui'):
        if not p.exists():continue
        raw=rd(p)
        def window(mat):
            name=mat[1];text=mat[0];lines=text.splitlines(True)
            idx=[i for i,line in enumerate(lines)if 'effectbuttonType={' in line]
            if not idx:return text
            # Never move a layer through nested containers or other UI declarations.
            if idx[-1]+1-idx[0]!=len(idx):return text
            layers=[Layer(lines[i],b,guard)for i in idx]
            result=[]
            for g in order(layers):
                h=layers[g[0]]
                line=h.line
                if len(g)>1:
                    items=[layers[i]for i in g]
                    old.update(a.fx for a in items)
                    key=combined(items)
                    line=FX.sub('effect="'+key+'"',line)
                    stats[h.sprite]+=len(g)-1
                    plan.append([name,key,[a.name for a in items]])
                result.append(line)
            return ''.join(lines[:idx[0]]+result+lines[idx[-1]+1:])
        t=WIN.sub(window,raw);write(p,t)
    return stats,generated,old,plan

def pack_buttons(m,source,new,old,mods):
    refs=set()
    for mod in mods:
        for path in (mod/'interface').rglob('*.gui'):
            refs.update(re.findall(r'\beffect\s*=\s*"(\w+)"',rd(path)))
    assert not set(new)-refs
    retired=old-refs
    # Delete only obsolete passive definitions. No action, shortcut or resource is removed.
    for p,t in source.items():
        def drop(x):
            if x[1]not in retired:return x[0]
            assert PASS.fullmatch(norm(x[2])) and x[1].startswith('dq')
            return ''
        write(p,re.sub(r'\n{4,}','\n\n',DEF.sub(drop,t)) if any(k in retired for k in re.findall(r'(?m)^(\w+) = \{',t))else t)
    # Match the conservative chunk size used by the base generator.
    chunks=[]
    for block in new.values():
        assert len(block)<109000
        if not chunks or len(chunks[-1])+len(block)>110000:chunks.append('# DTP 12.8.4 | shared visual states\n')
        chunks[-1]+=block+'\n'
    for i,t in enumerate(chunks):
        write(m/('common/button_effects/dtp_buttons_ram_%02d.txt'%(i+1)),t)
    return len(retired)


WRAPPER=re.compile(r'optimize_memory AND = \{ exists = event_target:(dtp_evs?|dtp_lv|dtp_pv) event_target:\1 = \{ (dx[a-z0-9]{5}|dtp_(?:p?ok)_\w+) = yes \} \}')
LIMIT=re.compile(r'(?ms)^([ \t]*)limit = \{\n(.*?)^\1\}')
WORDS=re.compile(r'\b(?:dx[a-z0-9]{5}|dtp_(?:p?ok)_\w+|dz[a-z0-9]{6})\b')
HOT={'from = { has_country_flag = dtp_pe_rm }':'dtp_mem_remove',
     'from = { dxa850p = yes }':'dtp_mem_force',
     'from = { check_variable = { which = dtp_years value <= 0 } }':'dtp_mem_permanent'}
UNSAFE=re.compile(r'["#$\[\]@]|\b(?:[Pp][Rr][Ee][Vv]\w*|this|from\w*|root|custom_tooltip|hidden_trigger|trigger_if|trigger_else|event_target|exists_scope|parameter|tooltip|save_event_target_as|random\w*)\b',re.I)
def intern_guards(m,ts):
    """Reuse strictly identical conditions. No rewriting of action selectors,
    player permissions in allow, custom_tooltip text, or the actions themselves."""
    by_body={v.removeprefix('optimize_memory '):k for k,v in ts.items()if k.startswith('dz') and v.startswith('optimize_memory ')}
    events={p:rd(p) for p in sorted((m/'events').glob('dtp_dispatch_*.txt'))}
    use=co.Counter(norm(a[2]) for text in events.values()for a in LIMIT.finditer(text))
    extra={v:k for v,k in HOT.items() if use[v]>=200 and v not in by_body}
    assert not (set(extra.values()) & set(ts))
    if extra:
        defs='# DTP 12.8.4 | reused, parameter-free triggers\n'
        for v,k in extra.items():defs+=k+' = {\n    optimize_memory\n    '+v+'\n}\n\n'
        write(m/'common/scripted_triggers/dtp_scripted_triggers_ram.txt',defs)
    by_body.update(extra)
    stats=co.Counter()
    def visit(a):
        test=norm(a[2]);k=by_body.get(test)
        # Compare full tests on FROM, including comparison operators and thresholds.
        if not k or not test.startswith('from = { ') or not (test in HOT or re.fullmatch(
                r'from = \{ (?:has_country_flag = dtp_pe_open )?(?:check_variable = \{ which = dtp_(?:pe(?:tab|pg|cat)|pidx|resmode|monx) value = \d+ \} )+\}',test)):
            return a[0]
        assert parse(test)==parse(a[2])
        stats[k]+=1
        return a[1]+'limit = { '+k+' = yes }'
    for f,txt in events.items():write(f,LIMIT.sub(visit,txt))
    return dict(calls=sum(stats.values()),conditions=len(stats),new=len(extra))

def flatten(m):
    """Eliminate only private one-use wrappers, not the condition they test.
    The child must be the sole test in exactly the same event_target scope."""
    trig=triggers(m);ts=blocks(trig)
    fileset={p:rd(p) for folder in ('common','events') for p in sorted((m/folder).rglob('*.txt'))}
    counts=co.Counter(w for txt in fileset.values() for w in WORDS.findall(txt))
    outside=set()
    for pat in ('interface/*.gui','interface/*.gfx','localisation/*/*.yml'):
        for f in m.glob(pat):outside.update(WORDS.findall(rd(f)))
    bodies={};drop=set();bybody={};alias={}
    for k,t in ts.items():
        if not re.fullmatch('dz[a-z0-9]{6}',k):continue
        a=WRAPPER.fullmatch(norm(t))
        if not a:continue
        scope,q=a.groups()
        if q in outside or q not in ts or counts[q]!=2:continue
        child=ts[q].strip()
        if not child.startswith('optimize_memory\n') or UNSAFE.search(child):continue
        leaf=child.split('\n',1)[1].strip()
        if not leaf or len(leaf)>4096:continue
        mt=re.search(r'(?m)^([ \t]*)'+q+r' = yes\s*$',t)
        if not mt:continue
        assert t.count(q)==1 and q not in drop
        # The nested scope already supplies the implicit AND. No new evaluation context.
        body=t.replace(q+' = yes',norm(leaf))
        assert parse(norm(leaf))==parse(leaf)
        drop.add(q)
        bodies[k]=k+' = {'+body+'}'
        canon=norm(body)
        if canon in bybody and k not in outside:alias[k]=bybody[canon]
        else:bybody[canon]=k
    # Merge identical wrappers only where all other references are simple calls.
    if alias:
        references=co.Counter()
        for txt in fileset.values():references.update(re.findall(r'\b(dz[a-z0-9]{6})\s*=\s*(?:yes|no)\b',txt))
        alias={k:v for k,v in alias.items() if references[k]+1==counts[k]}
    def replace_def(a):
        k=a[1]
        if k in drop or k in alias:return ''
        return bodies.get(k,a[0])
    def remap(a):return alias.get(a[0],a[0])
    link=re.compile(r'\bdz[a-z0-9]{6}\b(?=\s*=\s*(?:yes|no)\b)')
    for p,t in fileset.items():
        if p in trig and p.name.startswith('dtp_scripted_triggers'):
            t=DEF.sub(replace_def,t)
            t=re.sub(r'\n{4,}','\n\n',t)
        if alias:t=link.sub(remap,t)
        if t!=fileset[p]:write(p,t)
    for p in fileset:
        assert not (set(WORDS.findall(rd(p)))&(drop|set(alias))),p
    return dict(inline=len(drop),shared=len(alias))

INDEX=re.compile(r'from\s*=\s*\{\s*check_variable\s*=\s*\{\s*which\s*=\s*dtp_pidx\s+value\s*=\s*(\d+)\s*\}\s*\}')
def seats(m):
    """Reuse the existing sixteen FROM tests only within per-seat trigger tables.
    Keep the target existence and ownership tests in the original order."""
    source=triggers(m)
    lookup={}
    for k,t in conditions(source).items():
        if not k.startswith('dz'):continue
        match=INDEX.fullmatch(t.removeprefix('optimize_memory '))
        if match:lookup[match[1]]=k
    assert len(lookup)==16
    stats=co.Counter()
    def share(a):
        if not a[1].startswith('dw') or len(INDEX.findall(a[2]))!=16:return a[0]
        assert set(INDEX.findall(a[2]))==set(lookup)
        stats['tables']+=1
        stats['checks']+=16
        return INDEX.sub(lambda item:lookup[item[1]]+' = yes',a[0])
    for f,t in source.items():
        if f.name.startswith('dtp_scripted_triggers'):write(f,DEF.sub(share,t))
    return dict(stats)

def grants(m):
    """Hoist only long, identical pure FROM predicates. Preserve fail_text,
    the tooltip containers, click effects, recipient checks and all amounts."""
    path=m/'common/button_effects/dtp_gifts.txt'
    raw=rd(path)
    terms=co.Counter()
    def walk(b,mode,lookup=None):
        for row in b:
            k,op,body=row
            if op!='=' or not isinstance(body,list):continue
            if k=='from':
                test=ser([row],True)
                if (test.count('{')>=3 and len(test)>77 and
                    re.fullmatch(r'from = \{ [a-zA-Z0-9_ ={}<>!-]+\}',test) and
                    not re.search(r'\b(?:root|prev|this|event_target|exists|hidden_effect|fail_text|custom_tooltip)\b',test) and
                    'which = dtp_g_' in test):
                    if mode=='count':terms[test]+=1
                    elif test in lookup:row[:]=[lookup[test],'=','yes']
            elif k in ('allow','potential','custom_tooltip','OR','AND','NOT'):
                walk(body,mode,lookup)
    for k,v in DEF.findall(raw):
        if re.fullmatch('dtp_g_entry[0-9]+',k):walk(parse(v),'count')
    repeated={s:'dtp_mg_%02d'%(j+1) for j,s in enumerate(sorted(k for k,n in terms.items()if n>=10))}
    if not repeated:return {}
    def rewrite(a):
        if not re.fullmatch('dtp_g_entry[0-9]+',a[1]):return a[0]
        tree=parse(a[2])
        walk(tree,'rewrite',repeated)
        t='\n    '.join(ser([q],True) for q in tree)
        return a[1]+' = {\n    '+t+'\n}'
    write(path,DEF.sub(rewrite,raw))
    path=m/'common/scripted_triggers/dtp_gifts.txt'
    added='\n'.join(k+' = {\n    optimize_memory\n    '+s+'\n}\n' for s,k in repeated.items())
    write(path,rd(path).rstrip()+'\n\n# 12.8.4 | catalogue guards\n'+added)
    return dict(calls=sum(terms[s] for s in repeated),conditions=len(repeated))


def upgrade(mods):
    m=mods[0]
    assert 'version="'+OLD+'"' in rd(m/'descriptor.mod')
    assert not (m/'common/button_effects/dtp_buttons_ram_01.txt').exists()
    source=buttons(m);tr=triggers(m)
    stats,new,old,plan=combine(m,conditions(source),conditions(tr))
    gone=pack_buttons(m,source,new,old,mods)
    report={'merged':dict(stats),'sets':len(plan),'shared_buttons':len(new),'retired_buttons':gone}
    report['limits']=intern_guards(m,conditions(tr))
    report['triggers']=flatten(m)
    report['seats']=seats(m)
    report['grants']=grants(m)
    for mod in mods:
        for f in (mod/'descriptor.mod',mod.parent/(mod.name+'.mod'),mod/'README.txt'):
            if f.is_file():write(f,rd(f).replace(OLD,NEW))
    for f in (m/'localisation').glob('*/*.yml'):
        if '§g'+OLD+'§!' in rd(f):write(f,rd(f).replace('§g'+OLD+'§!','§g'+NEW+'§!'))
    f=m/'tools/test_native_icons.py'
    if f.is_file():write(f,rd(f).replace("'"+OLD+"'","'"+NEW+"'"))
    f=m/'tools/gen3.py'
    if f.is_file() and '"memory84.py"' not in rd(f):
        src=rd(f);q='"fix128.py", "fix129.py", "active83.py"'
        assert src.count(q)==1
        write(f,src.replace(q,q+', "memory84.py"').replace('# DTP 12.8.3. On a clean target','# DTP 12.8.4. On a clean target'))
    print(json.dumps(report,indent=2))
    return report,plan

if __name__=='__main__':upgrade([Path(p)for p in sys.argv[1:]])
