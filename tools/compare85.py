#!/usr/bin/env python3
"""Compare a finished 12.8.5 directory with the matching previous distribution.
python3 -B tools/compare85.py /path/to/12.8.4.zip"""
from pathlib import Path
import sys,re,zipfile,collections
from share85 import expand,norm,PRE
from planets85 import wording,locale
from optimize import parse
def compare(z,m):
    def read(b):return b.decode('utf-8-sig')
    prefix='dtp_toolpack/'
    files={p.relative_to(m.parent).as_posix():p.read_bytes()for mod in (m,m.parent/'dtp_toolpack_uiod')
           for k in ('common','events','gfx','interface','localisation') for p in (mod/k).rglob('*')if p.is_file()}
    prior={q:z.read(q)for q in z.namelist() if len(q.split('/'))>2 and q.split('/')[1]in ('common','events','gfx','interface','localisation') and not q.endswith('/')}
    assert prior.keys()<=files.keys()
    assert 'version="12.8.4"'in read(z.read('dtp_toolpack.mod'))
    assert 'version="12.8.5"'in (m/'descriptor.mod').read_text()
    def defs(data,root):
        out={}
        for q,b in data.items():
            if q.startswith(prefix+'common/'+root+'/'):
                for k,v in re.findall(r'(?ms)^(\w+) = \{(.*?)^\}',read(b)):
                    assert k not in out
                    out[k]=norm(v)
        return out
    before=defs(prior,'button_effects');after=defs(files,'button_effects')
    bank={k:v.removeprefix('optimize_memory ')for d in ('scripted_effects','scripted_triggers')for k,v in defs(files,d).items()if k.startswith(PRE)}
    assert len(bank)==15 and len(before)==14104
    for k,v in before.items():
        assert expand(after[k],bank)==v,k
    acts=lambda d:{k for k,v in d.items()if not v.endswith('effect = { }')}
    assert len(acts(before))==9357 and acts(before)<=acts(after)
    assert all(k.startswith('dtp_w_')for k in after.keys()-before.keys())
    print('OK — expanded 15 helpers. All',len(before),'prior button definitions, including',len(acts(before)),'action handlers, match in order with original conditions and tooltips.')
    print('New actions:',len(acts(after)-acts(before)),'including',sum(k.startswith('dtp_w_r')and k[-1].isdigit() for k in acts(after)-acts(before)),'seat/row bindings.')
    base=prefix+'common/'
    for cat in ('scripted_effects','scripted_triggers'):
        a,b=defs(prior,cat),defs(files,cat)
        diff={k for k in a if b.get(k)!=a[k]}
        assert diff==({'dtp_vsync','dtp_v_new_seat'} if cat=='scripted_effects'else set()),diff
        for key in diff:
            # Only insertion at the start of these two functions is permitted.
            assert b[key].endswith(a[key].removeprefix('optimize_memory '))
    labels=wording()
    for q,b in prior.items():
        if q.startswith(base+'button_effects/'):continue
        if q.endswith('/dtp_events.txt'):
            a=read(files[q])
            a,n=re.subn(r'(?ms)^\toption = \{\n\t\tname = dtp_peopt_worlds\n.*?^\t\}\n','',a)
            assert n==14 and a==read(b)
        elif q.endswith('/dtp_dispatch_01.txt'):
            a=read(files[q]).replace('if = { limit = { NOT = { check_variable = { which = dtp_act value = 7 } } } dxgtkrc = yes }','dxgtkrc = yes')
            assert a.replace(' dtp_w_begin = yes','')==read(b)
        elif q.endswith('/dtp_planet_editor.gui'):
            key=lambda g:collections.Counter(re.findall(r'\beffect="(\w+)"',g))
            k=key(read(b))-key(read(files[q]));assert k=={'dqz75occ':10},k
            assert not collections.Counter(re.findall(r'effectbuttonType=\{name="(\w+)"',read(b)))-collections.Counter(re.findall(r'effectbuttonType=\{name="(\w+)"',read(files[q])))
        elif q.endswith('/dtp_planet_windows.gui'):
            assert re.findall('effect="(.*?)"',read(b))==re.findall('effect="(.*?)"',read(files[q]))
        elif q.endswith('.yml'):
            def loc(t):return dict(re.findall(r'(?m)^ (\S+?):0 "(.*)"$',read(t)))
            x=loc(b.replace(b'12.8.4',b'12.8.5'));y=loc(files[q])
            assert x.keys()==y.keys() and set(k for k in x if x[k]!=y[k])<=set(labels),q
        elif q in (base+'scripted_effects/dtp_scripted_effects.txt',base+'scripted_effects/dtp_scripted_effects_03.txt'):continue
        else:assert files[q]==b,q
    print('OK — unchanged DDS, sprite bindings, traditional planet picker, other dispatch actions, monthly hooks and previous localisation keys. Added per-language keys:',len(locale())+1)
    def metrics(x):
        j=[v for q,v in x.items()if q.startswith((base,prefix+'events/'))and q.endswith('.txt')]
        return dict(script_bytes=sum(map(len,j)),assignments=sum(len(re.findall(rb'(?<![<>!])=',v))for v in j),dds=sum(q.endswith('.dds')for q in x))
    print('12.8.4',metrics(prior))
    print('12.8.5',metrics(files))
if __name__=='__main__':
    with zipfile.ZipFile(sys.argv[1])as archive:compare(archive,(Path(__file__).resolve().parents[1]/'dtp_toolpack'))

