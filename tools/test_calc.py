#!/usr/bin/env python3
"""DTP 12.8.8. Grants calculator (amount and term, no presets) and row icons, run through the actual generated clauses.
python3 -B tools/test_calc.py [mod]"""
from test_gifts import *
from test_orbit import controls
import re as _re
def amt(g):return g.p.v['dtp_g_amt']
def key(g,k):
    # the variant on screen: with the keyboard digit, without it, or Alt+digit
    if k.isdigit():
        names=[n for n in ('dtp_g_k'+k,'dtp_g_q'+k) if shown(g,n)]
        assert len(names)==1,(k,names);click(g,names[0])
    else:click(g,'dtp_g_'+k)
def typ(g,s):
    for ch in s:key(g,ch)
def keypad():
    g=Sandbox();p=g.p;press(g,'home')
    assert shown(g,'dtp_g_field') and shown(g,'dtp_g_khint') and shown(g,'dtp_g_k1') and not shown(g,'dtp_g_q1')
    assert amt(g)==10
    typ(g,'37');assert amt(g)==37                 # the first digit starts a new number
    typ(g,'5');assert amt(g)==375
    key(g,'kbs');assert amt(g)==37
    typ(g,'0');assert amt(g)==370
    key(g,'kneg');assert amt(g)==-370
    key(g,'kbs');assert amt(g)==-37
    typ(g,'00');assert amt(g)==-1000              # bonuses stop at -1000..1000
    key(g,'kclr');assert amt(g)==0
    assert not enabled(g,'dtp_g_entry1')          # a zero amount is refused
    key(g,'kneg');typ(g,'25');assert amt(g)==-25
    click(g,'dtp_g_tfo');click(g,'dtp_g_fieldo')
    typ(g,'8');assert amt(g)==-8                  # back in the field the number starts again, keeping its sign
    click(g,'dtp_g_a7');assert amt(g)==-87        # Alt+digit
    p.flags.add('dtp_kbd_off')
    assert shown(g,'dtp_g_q1') and not shown(g,'dtp_g_k1')
    typ(g,'1');assert amt(g)==-871 or amt(g)==-1000
    p.flags.discard('dtp_kbd_off')
    # monthly income: totals for one year and the whole term
    press(g,'cat4');calc(g,'T10A')
    typ(g,'150');assert amt(g)==150 and p.v['dtp_g_cy']==1800 and p.v['dtp_g_ct']==18000
    assert shown(g,'dtp_g_sum4') and shown(g,'dtp_g_khint')       # hint on the left, totals on the right
    calc(g,'TC');assert shown(g,'dtp_g_sum4i') and not shown(g,'dtp_g_sum4')
    calc(g,'T100A');typ(g,'9999');assert amt(g)==9999 and p.v['dtp_g_big']==1 and shown(g,'dtp_g_sum4b')
    typ(g,'9');assert amt(g)==10000               # income stops at 10000 a month
    calc(g,'T10');assert p.v['dtp_g_big']==0 and p.v['dtp_g_ct']==1200000
    # stock: positive only, no minus key
    press(g,'cat5');assert not shown(g,'dtp_g_kneg') and shown(g,'dtp_g_stock_note') and shown(g,'dtp_g_field')
    typ(g,'15000');assert amt(g)==15000
    typ(g,'00');assert amt(g)==1000000
    typ(g,'9');assert amt(g)==1000000            # no overflow past the limit
    key(g,'kclr');typ(g,'15');click(g,'dtp_g_k000');assert amt(g)==15000
    click(g,'dtp_g_k000');assert amt(g)==1000000  # 15000000 is cut to the stock limit
    key(g,'kclr');typ(g,'734');press(g,'entry99');choose(g,[2,4])   # the model's storage cap is 1000
    assert g.stock[(g.users[1],'energy')]==734 and g.stock[(g.users[3],'energy')]==734
    press(g,'cat6');assert not shown(g,'dtp_g_field') and not shown(g,'dtp_g_fieldo') and shown(g,'dtp_g_k1') and not shown(g,'dtp_g_kneg')
    press(g,'cat1');press(g,'active');assert not shown(g,'dtp_g_field') and not shown(g,'dtp_g_kbs')
    print('OK — keypad digits, keyboard on/off and Alt variants, minus, erase, clear, fresh number after a field switch, 000, limits, zero refused, income totals, overflow guard')
def term():
    g=Sandbox();p=g.p;press(g,'home')
    y=lambda:p.v['dtp_g_y']
    assert y()==5 and shown(g,'dtp_g_tfo') and shown(g,'dtp_g_field') and not shown(g,'dtp_g_tf')
    assert not [k for k in B if _re.fullmatch(r'dtp_g_(v\d_\d+|y\d)',k)]     # no preset rows: everything is typed
    click(g,'dtp_g_tfo');assert shown(g,'dtp_g_tf') and shown(g,'dtp_g_fieldo') and not shown(g,'dtp_g_field')
    assert not shown(g,'dtp_g_kneg')                 # a term has no sign
    a=amt(g);typ(g,'7');assert y()==7 and amt(g)==a  # the first digit starts a new term, the amount stays
    typ(g,'5');assert y()==75
    typ(g,'0');assert y()==500                       # 750 is cut to 500
    typ(g,'9');assert y()==500                       # 500 years at most
    key(g,'kbs');assert y()==50
    key(g,'kclr');assert y()==0 and shown(g,'dtp_g_tf0') and not shown(g,'dtp_g_tf')
    typ(g,'12');assert y()==12
    click(g,'dtp_g_fieldo');click(g,'dtp_g_tfo');typ(g,'3');assert y()==3   # back in the field the term starts again
    click(g,'dtp_g_k000');assert y()==500            # 3000 years are cut to 500
    click(g,'dtp_g_fieldo');assert shown(g,'dtp_g_field') and shown(g,'dtp_g_tfo')
    typ(g,'25');assert amt(g)==25 and y()==500
    # monthly income: totals for any term
    press(g,'cat4');typ(g,'1000');click(g,'dtp_g_tfo');typ(g,'7')
    assert amt(g)==1000 and y()==7 and p.v['dtp_g_cy']==12000 and p.v['dtp_g_ct']==84000 and p.v['dtp_g_big']==0
    typ(g,'00');assert y()==500 and p.v['dtp_g_big']==1 and shown(g,'dtp_g_sum4b')
    key(g,'kbs');assert y()==50 and p.v['dtp_g_big']==0 and p.v['dtp_g_ct']==600000
    click(g,'dtp_g_fieldo');key(g,'kneg');assert amt(g)==-1000 and p.v['dtp_g_ct']==-600000
    # stock has no term: the keypad types the amount even if the term was chosen
    click(g,'dtp_g_tfo');press(g,'cat5');assert not shown(g,'dtp_g_tf') and not shown(g,'dtp_g_tfo') and shown(g,'dtp_g_field')
    typ(g,'40');assert amt(g)==40
    # game effects: no amount, digits type the term; the effect lasts that many years
    press(g,'cat6');assert shown(g,'dtp_g_tf') and not shown(g,'dtp_g_tfo') and not shown(g,'dtp_g_fieldo')
    typ(g,'8');assert y()==8
    press(g,'cat1');assert shown(g,'dtp_g_tf')       # the choice stays with the categories that have both
    press(g,'home');assert shown(g,'dtp_g_field') and y()==5
    print('OK — term typed by digits and keyboard, field choice, 0..500 years, erase and clear, no presets, stock without term, game effects type the term, totals for any term')
def shortcuts():
    # no other visible control in the grants window takes the same keys
    for path in (M,M.parent/'dtp_toolpack_uiod'):
        f=path/'interface/dtp_planet_editor.gui'
        if not f.exists():continue
        lines=[l for l in rd(f).splitlines() if 'shortcut=' in l]
        g=Sandbox();press(g,'home')
        for cat in (1,4,5,6,7):
            if g.p.v['dtp_g_cat']!=cat:press(g,'cat'+str(cat))
            keys={}
            for l in lines:
                e=_re.search(r'effect="(\w+)"',l)[1]
                if e not in B:continue
                if not g.test(obj(B[e])['potential'],[g.player]):continue
                k=_re.search(r'shortcut="([^"]+)"',l)[1]
                assert k not in keys,(path.name,cat,k,keys.get(k),e)
                keys[k]=e
            want={str(d) for d in range(10)}|{'alt+%d'%d for d in range(10)}|{'BACKSPACE','DEL'}|({'KP_MINUS'} if cat<5 else set())
            assert want<=set(keys),(cat,want-set(keys))
    print('OK — keypad shortcuts unique on screen in base GUI and UIOD')
def icons():
    rows={r.i:r for r in catalog(M)}
    gfx=rd(M/'interface/dtp_gameicons.gfx')+rd(M/'interface/dtp_gift_icons.gfx')
    sprites=dict(_re.findall(r'name = "(GFX_dtp_\w+)"\s*textureFile = "([^"]+)"',gfx))
    for path in (M,M.parent/'dtp_toolpack_uiod'):
        f=path/'interface/dtp_planet_editor.gui'
        if not f.exists():continue
        s=rd(f)
        ent={int(a):(int(x),int(y)) for a,x,y in _re.findall(r'name="dtp_g_entry(\d+)" position=\{x=(-?\d+) y=(-?\d+)\}',s)}
        side = 20 if 'name="dtp_g_home" position={x=-296 y=65}' in s else 24
        ico=_re.findall(r'name="dtp_g_ico(\d+)" position=\{x=(-?\d+) y=(-?\d+)\} size=\{x=%s y=%s\} quadTextureSprite="(\w+)" effect="dtp_g_entry(\d+)" alwaysTransparent=yes'%(side,side),s)
        assert len(ico)==len(rows)==len(ent)==511
        for i,x,y,spr,e in ico:
            i=int(i);assert i==int(e) and ent[i]==(int(x)-6,int(y)-3) and spr in sprites,(i,spr)
        for k in ('dtp_g_refresh','dtp_g_read','dtp_g_none'):assert 'name="'+k+'"' not in s
    loc=rd(M/'localisation/russian/dtp_gifts_l_russian.yml')
    assert '£' not in ''.join(l for l in loc.splitlines() if l.startswith(' dtp_g_entry'))
    for lang in (M/'localisation').iterdir():
        t=rd(lang/('dtp_gifts_l_'+lang.name+'.yml'))
        for k in ['dtp_g_field','dtp_g_field_tt','dtp_g_kneg','dtp_g_kneg_tt','dtp_g_kbs','dtp_g_kbs_tt','dtp_g_kclr','dtp_g_kclr_tt',
                  'dtp_g_khint','dtp_g_sum4','dtp_g_sum4i','dtp_g_sum4b','dtp_g_zero','dtp_g_k000','dtp_g_k000_tt','dtp_g_noamt','dtp_g_once']+['dtp_g_d%d%s'%(d,s) for d in range(10) for s in ('','_tt')]:
            assert _re.search(r'(?m)^ '+k+r':0 "',t),(lang.name,k)
        assert '±' not in t and '$LIM$' not in t and '$D$' not in t
    print('OK — 511 row icons in base GUI and UIOD, sprites defined, removed buttons gone, keypad texts in ten languages')
if __name__=='__main__':
    keypad();term();shortcuts();icons()
