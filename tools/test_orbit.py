#!/usr/bin/env python3
"""DTP 12.4.0 offline UI and regression tests. Run python3 -B tools/test_orbit.py.
No game files needed. Checks generated clauses in test_workshop's small game model.
Does not emulate the native engine, actual fonts, clipping or network transport.
"""
import sys,re,struct,itertools
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from test_workshop import M,rd,Run,Model,B,F,T,parse,obj,defs,actual
def parts(s):return re.findall(r'(?ms)^(\w+) = (\{.*?^\})',s)
def controls(s):
    for line in s.splitlines():
        if 'effectbuttonType={' not in line:continue
        d=dict(re.findall(r'([A-Za-z]+)="([^"]+)"',line))
        # GUI booleans can be unquoted.
        if re.search(r'\balwaysTransparent\s*=\s*yes\b',line):d['alwaysTransparent']='yes'
        d['x'],d['y'],d['w'],d['h']=map(int,re.findall(r'[xy]=(-?\d+)',line)[:4])
        yield d
def visible(g,d):return g.test(obj(B[d['effect']])['potential'],[g.player])
gui=rd(M/'interface/dtp_planet_editor.gui').split('name = "dtp_root"')[1]
main=list(controls(gui.split('name = "dtp_marks_grip"')[0]))
compact=next(d for d in main if d['name']=='dqsy9yxc')['h']==619
used={d['effect'] for d in main}
for f in M.glob('common/button_effects/dtp_buttons*.txt'):
    for k,s in parts(rd(f)):
        if k in used:B[k]=parse(s[1:-1])
B.update(defs(M/'common/button_effects/dtp_orbit.txt'))
B.update(defs(M/'common/button_effects/dtp_worlds.txt'))
T.update(defs(M/'common/scripted_triggers/dtp_worlds.txt'))
B.update(defs(M/'common/button_effects/dtp_fleets.txt'))
T.update(defs(M/'common/scripted_triggers/dtp_fleets.txt'))
for f in M.glob('common/scripted_triggers/dtp_scripted_triggers*.txt'):
    for k,s in parts(rd(f)):
        if k.startswith(('dz','dx','dw')):T[k]=parse(s[1:-1])
for f in M.glob('common/scripted_effects/dtp_scripted_effects*.txt'):
    for k,s in parts(rd(f)):
        if k in ('dyth6y12','dyszsbn5'):F[k]=parse(s[1:-1])
F.update(defs(M/'common/scripted_effects/dtp_shared85.txt'))
T.update(defs(M/'common/scripted_triggers/dtp_shared85.txt'))
class Session(Run):
    def __init__(self):
        super().__init__()
        self.grab=[];self.probes=0
    def pred(self,k,v,path):
        if k=='has_point_of_interest':self.probes+=1
        if k=='NOR':return not any(self.pred(a,b,path)for a,o,b in v)
        if k=='is_multiplayer':return v=='no'
        return super().pred(k,v,path)
    def run(self,nodes,path):
        if len(nodes)==1 and nodes[0][0]=='country_event' and obj(nodes[0][2])['id'] in ['dtp.1995','dtp.1996']:
            self.grab.append(obj(nodes[0][2])['id']);return
        for k,o,v in nodes:
            if k=='country_event' and obj(v)['id'] in ['dtp.1995','dtp.1996']:
                self.grab.append(obj(v)['id'])
        return super().run([row for row in nodes if not (row[0]=='country_event' and obj(row[2])['id'] in ['dtp.1995','dtp.1996'])],path)
    def use(self,name,c=None,force=False):
        self.context(c);d=obj(B['dtp_o_'+name])
        if not force:assert self.test(d['potential'],[self.actor]) and self.test(d['allow'],[self.actor]),name
        self.run(d['effect'],[self.actor])
def test_points():
    g=Session();g.tab(15);g.use('list')
    assert g.p.v['dtp_q_filter']==6 and 'dtp_q_open' in g.p.flags and not any(g.slots()[1:])
    g=Session();p=g.player;a=g.a
    g.click('shortcut');g.click('hot2');g.status([g.space[2]])
    pages=g.slots();old=g.scans
    g.use('hide')
    assert g.scans==old and not p.pois and 'dtp_marks_chain' not in p.chains
    assert a.pois and g.slots()==pages and 'dtp_q_undo' in p.flags
    a.flags.add('dtp_poi_off')
    g.click('hot3');g.status([g.space[2],g.space[3]])
    g.probes=0;g.click('hot4');assert g.probes==0
    g.hit('undo_h');g.status([g.space[2],g.space[3]])
    old=g.scans;g.use('show')
    assert old==g.scans and len(p.pois)==2 and not a.pois and g.slots()==pages
    g.use('hide',g.guest,True);assert 'dtp_poi_off' not in g.guest.flags
    g.use('hide');g.targets.pop('dtp_ml_1')
    g.use('show');assert len(p.pois)==2
    g.hit('tab6_');g.click('close');p.flags.discard('dtp_u_counted')
    sc=g.scans
    g.click('shortcut')
    assert g.scans==sc+1 and p.v['dtp_mcount']==2
    assert g.slots()[1:3]==[g.space[2],g.space[3]]
    g.targets.pop('dtp_tc_1',None);g.hit('tab3_');assert g.targets['dtp_tc_1'] is p and g.slots()[1:]==g.space[::3][:9]
    print('OK — personal POIs, visibility after undo, access, stale targets and single-pass marked list')
def check_overlap(items):
    for a,b in itertools.combinations(items,2):
        ox=min(a['x']+a['w'],b['x']+b['w'])-max(a['x'],b['x'])
        oy=min(a['y']+a['h'],b['y']+b['h'])-max(a['y'],b['y'])
        assert min(ox,oy)<=0,(a['name'],b['name'],ox,oy)
def test_layout():
    for mod in (M,M.parent/'dtp_toolpack_uiod'):
        f=mod/'interface/dtp_planet_editor.gui'
        if not f.exists():continue
        s=rd(f).split('name = "dtp_root"')[1]
        a,b=s.split('name = "dtp_marks_grip"')
        for data,offset,width in [(a,160,210),(b,656,28)]:
            dx,dy=map(int,re.search(r'position = \{ x = (-?\d+) y = (\d+) \}',data).groups())
            assert dx==-offset
            vw,vh=1280,720 if compact else 900
            for d in controls(data):
                x=vw+dx-width+d['x'];y=dy+d['y']
                assert x>=0 and y>=0 and x+d['w']<=vw and y+d['h']<=vh,(mod,d)
        extra=[d for d in controls(b) if d['name'].startswith('dtp_o_')]
        assert len(extra)==2
        for pin in extra:
            for d in controls(b):
                if d['name'] not in ['dtp_o_hide','dtp_o_show'] and not d['name'].startswith('dtp_q_panel_') and d['w']>2:check_overlap([d,pin])
    g=Session();g.tab(15);g.p.v.update(dtp_in=250,dtp_mcount=2)
    show=[d for d in main if d['w']>1 and visible(g,d)]
    check_overlap([d for d in show if d.get('tooltipText') and d.get('alwaysTransparent')!='yes'])
    assert [d['name'] for d in show if 'GFX_dtp_res_' in d['quadTextureSprite']]==['dqfgfr6d']
    g.p.v['dtp_last_ok']=0
    assert [d['name'] for d in main if 'GFX_dtp_res_' in d['quadTextureSprite'] and visible(g,d)]==['dqqr58xe']
    cards=[d for d in main if 140<=d['y']<=190 and d['x']>=-668 and d['x']<196 and (d['x'] in [-620,-187,-223] or d['name']=='dqabo3go')]
    for slot in range(1,17):
        g.p.v['dtp_pidx']=slot
        for tab in [8,2,7,16,11,12,15]:
            g.tab(tab)
            for active in (True,False):
                for key,val in [('dtp_tc_',g.a),('dtp_rcp_',g.b)]:
                    name=key+str(slot)
                    if active:g.targets[name]=val
                    else:g.targets.pop(name,None)
                shown=[d for d in cards if visible(g,d)]
                dual=tab in [8,2,7,16]
                assert len([d for d in shown if d['x']==-620])==2,(g.p.v,shown)
                assert len([d for d in shown if d['x']==-187])==(2 if dual else 0)
                assert any(d['name']=='dqabo3go' for d in shown)==dual
    print('OK — main and marks positions, home hit areas, result states and 224 target permutations')
def test_enter():
    for name,i,tab in [('leader',296,11),('relics',296,17),('empire',296,1),('fleet',268,14),('world',255,1),('tech',371,12)]:
        g=Session();g.tab(15)
        g.p.flags.update(['dtp_u_fed','dtp_arm_gm_kill'])
        g.use(name)
        assert g.called==[i] and g.p.v['dtp_dis']==1
        g.run(F['dtp_disarm'],[g.p])
        g.run(actual[i],[g.p])
        assert g.p.v['dtp_petab' if i==255 else 'dtp_edtab']==tab
        assert g.grab==['dtp.1996' if i==255 else 'dtp.1995']
        assert not g.p.flags.intersection({'dtp_open','dtp_u_fed','dtp_arm_gm_kill'})
    g=Session();g.p.flags.update(['dtp_u_clear','dtp_arm_fl_del']);g.a.flags.add('dtp_u_clear')
    g.use('close')
    assert not g.p.flags.intersection(['dtp_open','dtp_u_clear','dtp_arm_fl_del'])
    assert 'dtp_u_clear' in g.a.flags
    print('OK — six editor routes and closing only the current player’s confirmation')

def test_tabs():
    evs={obj(z)['id']:z for k,o,z in parse(rd(M/'events/dtp_events.txt')) if k=='country_event'}
    total=0
    for code,base,count,name in [('ed',1960,17,'editor'),('pe',1980,14,'planet')]:
        gui=rd(M/('interface/dtp_'+name+'_windows.gui'))
        assert gui.count('name = "dtp_grab"')==count and 'buttonText="dq8zseua"' not in gui
        assert gui.count('size = { width = 1120 height = %d }'%(700 if compact else 850))==count
        step=(26 if code=='ed' else 32) if compact else (32 if code=='ed' else 40)
        assert gui.count('width = 194 height = %d }'%step)==count*2+2
        for num in range(1,count+1):
            extra=int(code=='pe' or num==14)
            title='dtp_'+code+'_win_'+str(num)
            event=evs['dtp.'+str(base+num)]
            assert obj(event)['custom_gui']=='"'+title+'"'
            panel=gui.split('name = "'+title+'"')[1].split('name = "dtp_'+code+'_win_')[0]
            listheight=int(re.search(r'name = "option_list"[^}]*\}[^}]+x = 194 y = (\d+)',panel)[1])
            assert listheight>=step*(count+1+extra)
            for d in controls(panel):
                assert min(d['x'],d['y'])>=0 and d['x']+d['w']<=1120 and d['y']+d['h']<=(700 if compact else 850),(title,d)
            options=[(obj(v),obj(obj(v)['hidden_effect'])) for k,o,v in event if k=='option']
            assert len(options)==count+1+extra
            if code=='pe':assert [o['name'] for o,h in options][-2:]==['dtp_peopt_worlds','dtp_peopt_close']
            elif extra:assert [o['name'] for o,h in options][-2:]==['dtp_edopt_fleets','dtp_edopt_close']
            targets=set()
            for opt,he in options:
                assert 'custom_tooltip' in opt and 'name = '+opt['custom_gui'] in gui
                assert opt['custom_gui']=='"'+opt['name']+('_on' if opt['name'].endswith('_'+str(num)) else '')+'"'
                if opt['name'].endswith('_close'):
                    assert he['remove_country_flag']=='dtp_'+code+'_open' and he['dtp_disarm']=='yes'
                elif opt['name']=='dtp_edopt_fleets':
                    assert code=='ed' and num==14 and 'trigger' in opt and he['dtp_disarm']=='yes' and he['remove_country_flag']=='dtp_ed_open'
                    assert obj(he['if'])['dtp_nv_begin']=='yes' and he['dtp_vsync']=='yes'
                elif opt['name']=='dtp_peopt_worlds':
                    assert code=='pe' and 'trigger' in opt and he['dtp_disarm']=='yes' and he['remove_country_flag']=='dtp_pe_open'
                    assert obj(he['if'])['dtp_w_begin']=='yes' and he['dtp_vsync']=='yes'
                else:
                    sel=int(opt['name'].split('_')[-1]);targets.add(sel)
                    a={'dtp_'+code+'tab':str(sel),'dtp_'+code+'pg':'1','dtp_'+code+'cat':'1'}
                    b={obj(v)['which']:obj(v)['value'] for k,o,v in opt['hidden_effect'] if k=='set_variable'}
                    assert a.items()<=b.items(),(title,a,b)
                total+=1
            assert targets==set(range(1,count+1))
    print('OK — 31 editors,',total,'tab and close routes, tooltips, list height and panel bounds')
def textures():
    s=rd(M/'interface/dtp_toolpack.gfx')+'\n'+rd(M/'interface/dtp_announce.gfx');count=0
    for k,b in re.findall(r'(?ms)^\s*(?:spriteType|corneredTileSpriteType) = \{\s*name = "(GFX_dtp_[^"]+)"(.*?)^\s*\}',s):
        file=re.search(r'textureFile = "(gfx/interface/dtp/[^"]+\.dds)"',b,re.I)
        if not file:continue
        d=(M/file[1]).read_bytes();w,h=struct.unpack_from('<II',d,12)[::-1]
        fr=re.search('noOfFrames = ([0-9]+)',b);n=int(fr[1]) if fr else 1
        assert d[:4]==b'DDS ' and w%n==0 and len(d)==128+w*h*4,(k,w,h,len(d))
        border=re.search(r'borderSize = \{ x = (\d+) y = (\d+) \}',b)
        if border:assert w//n>=2*int(border[1]) and h>=2*int(border[2]),k
        count+=1
    assert count==222,count
    print('OK —',count,'DTP textures, 32-bit pixel sizes, frames and borders')
if __name__=='__main__':
    test_points();test_enter();test_layout();test_tabs();textures()

