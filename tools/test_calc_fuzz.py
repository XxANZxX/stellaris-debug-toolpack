"""DTP 12.8.9. Random key sequences on the grants calculator, compared with a plain model of it.
python3 -B tools/test_calc_fuzz.py"""
import random
import test_calc as T
LIM={1:1000,2:1000,3:1000,4:10000,5:1000000,6:1000,7:1000}
class Model:
    def __init__(s): s.cat=1;s.amt=10;s.y=5;s.fresh=True;s.neg=False;s.term=False
    def t(s): return s.cat>=6 or (s.term and s.cat!=5)
    def clamp(s):
        if s.cat<=4: s.amt=max(-LIM[s.cat],min(LIM[s.cat],s.amt))
        elif s.cat==5: s.amt=max(0,min(1000000,s.amt))
    def other(s): s.fresh=True;s.neg=False
    def digit(s,d):
        if s.t():
            if s.fresh: s.y=0;s.fresh=False
            if s.y<=99: s.y=s.y*10+d
            s.y=min(500,s.y)
        else:
            if s.fresh:
                if s.amt<0: s.neg=True
                s.amt=0;s.fresh=False
            if abs(s.amt)<=200000: s.amt=s.amt*10+(-d if s.amt<0 or (s.amt==0 and s.neg) else d)
        s.clamp()
def run(seed,n=150):
    r=random.Random(seed);g=T.Sandbox();T.press(g,'home');m=Model();v=g.p.v;log=[]
    for i in range(n):
        opts=['d']*12+['kbs','kbs','kclr','k000','cat','cat','A','Tm','kneg','kneg']
        o=r.choice(opts)
        if o=='d':
            d=r.randrange(10);T.click(g,'dtp_g_k%d'%d);m.digit(d);o='d%d'%d
        elif o=='kneg':
            if not T.shown(g,'dtp_g_kneg'):
                assert m.cat>4 or m.t();continue
            assert m.cat<=4 and not m.t();T.click(g,'dtp_g_kneg')
            if m.amt: m.amt=-m.amt
            else: m.neg=not m.neg
        elif o=='kbs':
            T.click(g,'dtp_g_kbs');m.fresh=False
            if m.t(): m.y//=10
            else: m.amt=int(m.amt/10)
        elif o=='kclr':
            T.click(g,'dtp_g_kclr');m.fresh=False
            if m.t(): m.y=0
            else: m.amt=0;m.neg=False
        elif o=='k000':
            T.click(g,'dtp_g_k000')
            if m.t():
                if m.fresh: m.y=0;m.fresh=False
                if m.y>0: m.y=500
            else:
                if m.fresh:
                    if m.amt<0:m.neg=True
                    m.amt=0;m.fresh=False
                if abs(m.amt)<=2000:m.amt*=1000
                else:m.amt=1000000 if m.amt>0 else -1000000
                m.clamp()
        elif o=='cat':
            c=r.randrange(1,8);
            if c==m.cat: continue
            T.press(g,'cat%d'%c);m.cat=c;m.other();m.amt={1:10,2:10,3:10,4:100,5:1000,6:1,7:1}[c]
            if c>=6:m.y=5
            o='cat%d'%c
        elif o=='A':
            if not T.shown(g,'dtp_g_fieldo'): continue
            T.click(g,'dtp_g_fieldo');m.term=False;m.other()
        elif o=='Tm':
            n2=[x for x in('dtp_g_tfo','dtp_g_tfo0') if T.shown(g,x)]
            if not n2: continue
            T.click(g,n2[0]);m.term=True;m.other()
        log.append(o)
        a,y=v['dtp_g_amt'],v['dtp_g_y']
        if (a,y)!=(m.amt,m.y): return seed,log[-10:],('got',a,y),('want',m.amt,m.y),'cat',m.cat
        if m.cat==4:
            cy=m.amt*12; assert v['dtp_g_cy']==cy
            big=m.y>0 and abs(cy)*m.y>2000000
            if bool(v['dtp_g_big'])!=big: return seed,'BIG',log[-6:],cy,m.y,v['dtp_g_big']
            if not big and v['dtp_g_ct']!=cy*m.y: return seed,'CT',v['dtp_g_ct'],cy*m.y
        sh=[x for x in('dtp_g_field','dtp_g_fieldo','dtp_g_noamt') if T.shown(g,x)]; st=[x for x in('dtp_g_tf','dtp_g_tf0','dtp_g_tfo','dtp_g_tfo0','dtp_g_once') if T.shown(g,x)]
        if len(sh)!=1 or len(st)!=1: return seed,'FIELDS',m.cat,sh,st
    return None
if __name__=='__main__':
    for seed in range(40):
        r=run(seed);assert r is None,r
    print('OK — 40 random sequences of 150 keys: amount, term, sign, limits, totals and visible fields match the model')
