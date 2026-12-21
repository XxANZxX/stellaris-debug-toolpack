#!/usr/bin/env python3
"""Compare a finished 12.8.6 directory with the matching previous distribution.
python3 -B tools/compare86.py /path/to/12.8.5.zip"""
from pathlib import Path
import sys,re,zipfile,collections
from share85 import norm
from fleets86 import wording,locale,batch,inv,back,ops,dispatcher,editor_events,editor_gui,main_gui
from optimize import parse
def compare(z,m):
    def read(b):return b.decode('utf-8-sig')
    prefix='dtp_toolpack/'
    files={p.relative_to(m.parent).as_posix():p.read_bytes()for mod in (m,m.parent/'dtp_toolpack_uiod')
           for k in ('common','events','gfx','interface','localisation') for p in (mod/k).rglob('*')if p.is_file()}
    prior={q:z.read(q)for q in z.namelist() if len(q.split('/'))>2 and q.split('/')[1]in ('common','events','gfx','interface','localisation') and not q.endswith('/')}
    assert prior.keys()<=files.keys()
    assert 'version="12.8.5"'in read(z.read('dtp_toolpack.mod'))
    assert 'version="12.8.6"'in (m/'descriptor.mod').read_text()
    def defs(data,root):
        out={}
        for q,b in data.items():
            if q.startswith(prefix+'common/'+root+'/'):
                for k,v in re.findall(r'(?ms)^(\w+) = \{(.*?)^\}',read(b)):
                    assert k not in out
                    out[k]=norm(v)
        return out
    before=defs(prior,'button_effects');after=defs(files,'button_effects')
    assert len(before)==14296
    for k,v in before.items():
        gate=ops() if k in batch else inv(back()) if k=='dqarljfg' else ''
        expected=v.replace('potential = {','potential = { '+gate,1) if gate else v
        assert norm(after[k])==norm(expected),k
    acts=lambda d:{k for k,v in d.items()if not v.endswith('effect = { }')}
    assert len(acts(before))==9499 and acts(before)<=acts(after)
    assert all(k.startswith('dtp_nv_')for k in after.keys()-before.keys())
    print('OK —',len(before),'prior button definitions retained, all',len(acts(before)),'action bodies match. Six additional visibility conditions for the two tabs and builder return.')
    print('New actions:',len(acts(after)-acts(before)),'including',sum(bool(re.fullmatch(r'dtp_nv_r\d+_\d+',k)) for k in acts(after)-acts(before)),'seat/row bindings.')
    base=prefix+'common/'
    for cat in ('scripted_effects','scripted_triggers'):
        a,b=defs(prior,cat),defs(files,cat)
        diff={k for k in a if b.get(k)!=a[k]}
        assert diff==({'dtp_vsync','dtp_v_new_seat','dtp_set_tf','dtp_disarm'} if cat=='scripted_effects'else set()),diff
        for key in diff:
            # Only insertion at the start of these functions is permitted.
            assert b[key].endswith(a[key].removeprefix('optimize_memory '))
    labels=wording()
    small='name="dqsy9yxc" position={x=-890 y=56} size={x=1100 y=619}'in read(prior[prefix+'interface/dtp_planet_editor.gui'])
    for q,b in prior.items():
        if q.startswith(base+'button_effects/'):continue
        if q.endswith('/dtp_events.txt'):
            a=read(files[q])
            a,n=re.subn(r'(?ms)^\toption = \{\n\t\tname = dtp_edopt_fleets\n.*?^\t\}\n','',a)
            assert n==1 and a==read(b)
        elif q.endswith('/dtp_dispatch_01.txt'):
            a=read(files[q])
            assert dispatcher(read(b))==a
            def events(text):return {d[0].split('\n')[1].strip():d[0] for d in re.finditer(r'(?ms)^country_event = \{.*?^\}',text)}
            x,y=events(read(b)),events(a)
            assert set(x)==set(y) and {k for k in x if x[k]!=y[k]}=={'id = dtp.30000','id = dtp.30002'}
            assert [l for l in read(b).splitlines() if 'set_owner ='in l or 'delete_fleet ='in l]==[l for l in a.splitlines() if 'set_owner ='in l or 'delete_fleet =' in l]
        elif q.endswith(('/dtp_planet_editor.gui','/dtp_editor_windows.gui')):
            target=main_gui(read(b),small)[0] if q.endswith('dtp_planet_editor.gui') else editor_gui(read(b),small)
            assert target==read(files[q])
            ids=lambda v:collections.Counter(re.findall(r'effectbuttonType=\{name="(\w+)"',read(v)))
            assert not ids(b)-ids(files[q])
        elif q.endswith('.yml'):
            def loc(t):return dict(re.findall(r'(?m)^ (\S+?):0 "(.*)"$',read(t)))
            x=loc(b.replace(b'12.8.5',b'12.8.6'));y=loc(files[q])
            assert x.keys()==y.keys() and set(k for k in x if x[k]!=y[k])<=set(labels),q
        elif q in (base+'scripted_effects/dtp_scripted_effects.txt',base+'scripted_effects/dtp_scripted_effects_03.txt'):continue
        else:assert files[q]==b,q
    print('OK — unchanged DDS, sprite bindings, manual picker, previous GUI IDs and other dispatchers, monthly hooks and previous localisation keys. Added per-language keys:',len(locale()))
    def metrics(x):
        j=[v for q,v in x.items()if q.startswith((base,prefix+'events/'))and q.endswith('.txt')]
        return dict(script_bytes=sum(map(len,j)),assignments=sum(len(re.findall(rb'(?<![<>!])=',v))for v in j),dds=sum(q.endswith('.dds')for q in x))
    print('12.8.5',metrics(prior))
    print('12.8.6',metrics(files))
if __name__=='__main__':
    with zipfile.ZipFile(sys.argv[1])as archive:compare(archive,(Path(__file__).resolve().parents[1]/'dtp_toolpack'))

