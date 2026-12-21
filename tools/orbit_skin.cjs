// DTP 12.4.1 • build-time only. Run after upgrade.py, with Node and @napi-rs/canvas.
// Draw each texture from primitives on a fresh canvas. No resampling existing game art.
const fs=require('fs'),path=require('path'),assert=require('assert');
const {createCanvas,Path2D,GlobalFonts}=require('@napi-rs/canvas');
const root=process.argv[2];if(!root)throw Error('Usage: node orbit_skin.cjs BASE_MOD');
const fp=path.join(root,'interface/dtp_toolpack.gfx');
let g=fs.readFileSync(fp,'utf8');
if (fs.existsSync('/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf'))GlobalFonts.registerFromPath('/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf','DTP');
const ice='#d9f4ff',cyan='#6de7ef',mint='#64edc2',sand='#ffcd75',blue='#89bcff',violet='#b6a2ff',red='#ff8793',salmon='#ffab79',ink='#09101f';
let ctx,W,H;
function mix(a,b,t){return '#'+[1,3,5].map(i=>Math.round(parseInt(a.slice(i,i+2),16)*(1-t)+parseInt(b.slice(i,i+2),16)*t).toString(16).padStart(2,'0')).join('')}
function a(c,opacity){return c+Math.round(Math.min(1,Math.max(0,opacity))*255).toString(16).padStart(2,'0')}
function gradient(x,y,u,v,...cols){let gr=ctx.createLinearGradient(x,y,u,v);cols.forEach((c,i)=>gr.addColorStop(i/(cols.length-1),c));return gr}
function slab(x,y,w,h,c){ctx.fillStyle=c;ctx.fillRect(x,y,w,h)}
function beam(x,y,r,c){const gr=ctx.createRadialGradient(x,y,0,x,y,r);gr.addColorStop(0,c);gr.addColorStop(1,c.slice(0,7)+'00');slab(x-r,y-r,2*r,2*r,gr)}
function box(x,y,w,h,r,c,line=null,l=1){ctx.beginPath();ctx.roundRect(x,y,w,h,r);if(c){ctx.fillStyle=c;ctx.fill()}if(line){ctx.lineWidth=l;ctx.strokeStyle=line;ctx.stroke()}}
function p(s,c,w=1.65,f=null){let v=new Path2D(s);if(f){ctx.fillStyle=f;ctx.fill(v)}if(c){ctx.strokeStyle=c;ctx.lineWidth=w;ctx.stroke(v)}return v}
function line(x,y,r,s,c,w=1){p('M'+x+' '+y+' L'+r+' '+s,c,w)}
function orb(x,y,r,c,stroke=false,w=1){ctx.beginPath();ctx.arc(x,y,r,0,Math.PI*2);if(stroke){ctx.lineWidth=w;ctx.strokeStyle=c;ctx.stroke()}else{ctx.fillStyle=c;ctx.fill()}}
function star(x,y,r,c){ctx.save();ctx.translate(x,y);ctx.scale(r/10,r/10);p('M0 -10 L2.1 -2.2 9 0 2.1 2.2 0 10 -2.1 2.2 -9 0 -2.1 -2.2 Z',null,0,c);ctx.restore()}
function rosette(x,y,r,rot,col,l=1){ctx.beginPath();ctx.ellipse(x,y,r,r*.44,rot,0,2*Math.PI);ctx.lineWidth=l;ctx.strokeStyle=col;ctx.stroke()}
function saveDDS(file,img){
 const w=img.width,h=img.height,buf=Buffer.alloc(128+w*h*4);
 // DDSD_CAPS | HEIGHT | WIDTH | PITCH | PIXELFORMAT, DDPF_RGB | ALPHAPIXELS
 const header={0:0x20534444,4:124,8:0x100f,12:h,16:w,20:4*w,76:32,80:0x41,88:32,92:0x00ff0000,96:0x0000ff00,100:0xff,104:0xff000000,108:0x1000};
 for(let [i,v] of Object.entries(header))buf.writeUInt32LE(v,Number(i));
 const bits=img.getContext('2d').getImageData(0,0,w,h).data;
 for(let j=0;j<bits.length;j+=4){buf[j+128]=bits[j+2];buf[j+129]=bits[j+1];buf[j+130]=bits[j];buf[j+131]=bits[j+3]}
 fs.writeFileSync(file,buf);return buf.length;
}
// 24 unit vector grid. Glyphs are kept within the unscaled sides of nine-slice controls.
const glyphs={
 home:'M3 11 12 3 21 11 M5 10V20H10V14H14V20H19V10',
 people:'M4 20V18C4 11 16 11 16 18V20Z M10 10A3.5 3.5 0 1 1 10.1 10 M16 5Q21 8 16 11 M17 14Q21 15 21 19',
 leader:'M6 3H18L17 7 12 8 7 7Z M8 10Q12 17 16 10 M3 21Q3 16 8 15L12 19 16 15Q21 16 21 21',
 sliders:'M3 6H7M12 6H21M3 12H13M18 12H21M3 18H5M10 18H21 M7 4H11V8H7ZM14 10H18V14H14ZM6 16H10V20H6Z',
 ship1:'M12 2 21 21 12 17 3 21Z M12 8V17',
 fleet:'M12 2 18 14 12 11 6 14Z M5 12 2 21 9 17 M19 12 22 21 15 17 M12 15V20',
 crown:'M3 6 8 11 12 4 16 11 21 6 19 17H5Z M6 20H18',
 shield:'M12 2 20 6V12Q19 18 12 22Q5 18 4 12V6Z M9 12 11 14 16 9',
 armor:'M8 3H16L21 9 17 21H7L3 9Z M4 8 12 13 20 8 M6 14 12 18 18 14',
 chain:'M10 7 13 4A5 5 0 0 1 20 11L17 14 M14 17 11 20A5 5 0 0 1 4 13L7 10 M8 16 16 8',
 handshake:'M2 8 6 5 11 7 M22 8 18 5 13 6 8 11Q10 14 14 10L20 16 15 21 9 19 3 13Z M14 17 16 19 M16 14 19 17 M21 9V14',
 log:'M5 3H19V21H5Z M9 8H16 M9 12H16 M9 16H14',
 book:'M12 7Q8 4 3 5V18Q8 17 12 20Q16 17 21 18V5Q16 4 12 7V20',
 gate:'M5 21V10A7 7 0 1 1 19 10V21 M9 21V10A3 3 0 0 1 15 10V21 M2 21H8 M16 21H22',
 gate_closed:'M5 21V10A7 7 0 1 1 19 10V21 M8 11 16 19 M8 19 16 11',
 chip:'M5 5H19V19H5Z M9 9H15V15H9Z M9 2V5 M15 2V5 M9 19V22 M15 19V22 M2 9H5 M2 15H5 M19 9H22 M19 15H22',
 test:'M4 12 10 18 21 6',
 flask:'M8 3H16M10 3V10L4 19Q3 21 7 21H17Q21 21 20 19L14 10V3 M8 14H16',
 clock:'M12 3A9 9 0 1 1 11.99 3 M12 7V12L16 14',
 range:'M8 4 3 4 3 9 M16 4H21V9 M3 15V20H8 M16 20H21V15 M12 7A5 5 0 1 1 11.99 7',
 speed:'M3 6 9 12 3 18 M10 6 16 12 10 18 M17 6 22 12 17 18',
 arrow_l:'M20 12H4 M11 5 4 12 11 19',arrow_r:'M4 12H20 M13 5 20 12 13 19',
 plus:'M4 12H20 M12 4V20',minus:'M4 12H20',close:'M6 6 18 18 M18 6 6 18',
 trash:'M3 6H21 M6 6 7 21H17L18 6 M9 6V3H15V6 M10 10V17 M14 10V17',
 warn:'M12 3 22 21H2Z M12 9V14 M12 17V17.25',
 unlock:'M5 11H19V21H5Z M8 11V8A4 4 0 0 1 16 8 M12 15V17',
 key:'M14 3A5 5 0 1 1 13 13L6 20H3V16L10 9A5 5 0 0 1 14 3 M16 7V7.5',
 flag:'M5 22V4Q9 2 13 5T21 5V14Q18 16 13 14T5 13',
 grid:'M3 3H10V10H3ZM14 3H21V10H14ZM3 14H10V21H3ZM14 14H21V21H14Z',
 mark:'M12 22Q4.5 14 4.5 9.5A7.5 7.5 0 1 1 19.5 9.5Q19.5 14 12 22Z M12 6.5A3 3 0 1 1 11.99 6.5',
 unmark:'M12 22Q4 13 5 8A7.2 7.2 0 0 1 17 4 M20 9Q20 14 12 22 M2 22 22 2',
 repeat:'M20 13Q19 20 12 20A8 8 0 1 1 18 6 M18 2V7H13',
 refresh:'M4 9Q11 -3 20 8L20 4 M20 8H15 M20 15Q13 27 4 16V20M4 16H9',
 jump:'M5 19 19 5H10 M19 5V14 M7 6H3V21H18V17',
 eye:'M2 12Q12 -1 22 12Q12 25 2 12Z M12 8.5A3.5 3.5 0 1 1 11.99 8.5',
 shield_plain:'M12 2 20 6V12Q19 18 12 22Q5 18 4 12V6Z',
 heart:'M12 21 4 13C-2 5 8 0 12 7C16 0 26 5 20 13Z',
 heart_broken:'M10 5C4 1 0 8 4 13L12 21 20 13C24 7 19 1 14 5L10 11 14 12 11 16',
 dove:'M3 17Q5 12 10 12L4 4Q13 5 15 11L20 8 22 11 18 13Q17 20 8 18L4 21Z',
 dna:'M6 2C6 13 18 11 18 22 M18 2C18 13 6 11 6 22 M7 5H17 M8 8H16 M8 16H16 M7 19H17',
 swords:'M4 3 8 4 20 19 M20 3 16 4 4 19 M3 14 9 20 M15 20 21 14',
 storm:'M6 14A4 4 0 0 1 6 6C8 0 17 1 18 7A4 4 0 0 1 19 14 M13 10 9 17H14L11 22',
 cloud:'M6 18C0 18 1 9 6 9C8 2 16 3 18 10C24 10 23 18 18 18Z',
 skull:'M7 17A8 8 0 1 1 17 17V21H7Z M8 11 10 12 M16 11 14 12 M12 18V21',
 hex:'M12 2 21 7V17L12 22 3 17V7Z M7 9 12 12 17 9 M12 12V18',
 give:'M2 14H7L11 16H15Q17 16 16 18L21 14Q24 15 21 18L15 21H6L2 19 M11 3H17V10H11Z',
 growth:'M3 20V4 M3 20H21 M7 15 12 10 15 13 21 6 M16 6H21V11',
 gavel:'M9 4 12 1 21 10 18 13Z M14 9 4 19 M12 20H22 M15 17H20',
 wrench:'M21 7A6 6 0 0 1 14 14L6 21 3 18 10 10A5 5 0 0 1 17 3L13 7 17 11Z',
 colony:'M3 21V12L9 9V5H15V9L21 12V21Z M9 21V15H15V21 M12 2V4',
 station:'M12 2 15 9 22 12 15 15 12 22 9 15 2 12 9 9Z M12 5A7 7 0 1 1 11.99 5',
 tentacle:'M3 19C14 17 1 2 14 3Q23 3 19 11Q15 16 13 10L15 8 M6 22Q11 20 12 15',
 ballot:'M8 4 11 7 16 2 M6 9 3 14V21H21V14L18 9Z M3 14H21',
 power:'M12 2V12 M7 5A9 9 0 1 0 17 5'
};
const nav={1:'map',2:'people',4:'sliders',5:'planet',6:'fleet',7:'handshake',8:'crown',9:'dna',10:'flask',11:'key',12:'log',15:'home',16:'gm'};
// Generic UI symbols only. Game-object artwork is bound by native_icons.py.
const nativeSections=new Set([3,5,6]);
const nativeItems=new Set(['energy','minerals','food','alloys','goods','influence','unity','nanites','clock','book','flask','leader','chip','dna','planet','fleet','colony']);
function icon(name,x,y,s,c,detail=ice){
 ctx.save();ctx.translate(x-s/2,y-s/2);ctx.scale(s/24,s/24);
 if(glyphs[name])p(glyphs[name],c,1.88);
 else if(name==='planet'){orb(12,12,7.15,c,true,1.8);rosette(12,12,11.3,-.47,c,1.45);orb(19.2,4,1.5,detail)}
 else if(['star','gm'].includes(name)){star(12,12,name==='gm'?8:11,c);if(name==='gm'){orb(12,12,9.5,c,true,1.4);star(20,5,3.8,detail)}}
 else if(name==='map'){const pts=[[4,7],[14,4],[20,13],[9,20],[9,12]];p('M4 7 14 4 20 13 9 20 9 12 4 7 M14 4 9 12 20 13',a(c,.85),1.25);pts.forEach(([u,v],i)=>{orb(u,v,i===4?3.5:2,ink);orb(u,v,i===4?2.75:1.9,i===4?detail:c)})}
 else if(name==='target'){orb(12,12,7.3,c,true,1.8);orb(12,12,2.1,detail);p('M12 2V6 M12 18V22 M2 12H6 M18 12H22',c,1.9)}
 else throw Error('Missing symbol '+name);
 ctx.restore()
}

const states={n:['#1b3148','#101e34','#41617a',cyan],on:['#503b26','#30251e','#cb9351',sand],go:['#145461','#0b333f','#29908f',mint],win:['#32365e','#1a2442','#686eaf',violet],warn:['#583525','#342020','#bb6d45','#ffb278'],dng:['#622534','#361827','#bf5365',red],key:['#233856','#132842','#476788',blue]};
const cat={1:cyan,2:blue,3:sand,4:mint,5:'#7ee3b5',6:'#96b7ff',7:'#a1d9ff',8:sand,9:blue,10:violet,11:salmon,12:cyan,15:cyan,16:violet};
const accents=[cyan,blue,violet,mint,sand];
function regular(kind,i,k,skin='normal'){
 const [t,b,bdr,c]=states[kind];
 let T=i===1?mix(t,c,.23):i===2?mix(t,ink,.5):t,B=i===1?mix(b,c,.09):i===2?mix(t,b,.55):b;
 let edge=i?mix(c,ice,i===1?.14:0):bdr;
 const isNav=skin==='nav'||skin==='ednav',sel=kind==='on';
 if(isNav&&!sel&&i===0){T='#102239';B='#101f35';edge='#1c344c'}
 if(isNav&&sel){T=i===1?'#175f6d':'#144958';B='#103445';edge=i?mint:'#368f9c'}
 if(skin==='tile'){T=mix('#0e203c',cat[k],i===1?.29:.12);B=mix('#101b30',cat[k],i===2?.021:.045);edge=i?cat[k]:mix('#162433',cat[k],.39)}
 const dH=H-1;box(.5,.5,W-1,dH,4.7,gradient(0,.5,0,H-1,T,B),edge,.94);
 line(5,1.65,W-5,1.65,a(ice,i===1?.19:.075),.8);
 if(isNav||skin==='tile'){
   const col=skin==='tile'?cat[k]:sel?cyan:i?ice:'#a6c1dc';
   if(i||sel)slab(1.7,5.5,2.1,H-11,col);
   if(skin==='nav'&&!nativeSections.has(k))icon(nav[k],20,H/2,19,col,sand);
   if(skin==='tile'){
    box(6,H/2-14,29,28,5,a(col,.114),a(col,.26),.8);
    if(!nativeSections.has(k))icon(nav[k],20.5,H/2,21,col,ice);
    p('M'+(W-14)+' '+(H/2-4)+'l4 4 -4 4',a(col,.8),1.6);
   }else if(sel)orb(W-13,H/2,2.2,cyan);
 }else if(skin==='ec'||skin==='ecl'){
    box(3,3,33,H-6,4,'#0a1424','#37536a',.9);
    line(38.5,7,38.5,H-7,'#344e68',.72);
 }else{
   if(sel){slab(2.2,5,2,H-10,sand);line(W-6,3,W-3,6,a(sand,.65),1)}
   if(kind==='dng'||kind==='warn'){
    line(W-11,H-3.5,W-7,H-7.5,a(c,.7),1);
    line(W-7.2,H-3.5,W-3.2,H-7.5,a(c,.7),1)
   }
   if(k){
      let color=({minus:salmon,plus:mint,mark:'#ff977d',map:cyan})[k]||c;
      if(sel)color=sand;
      icon(k,16.3,H/2+(i===2?.6:0),18.3,color,ice);
   }
   if(skin==='key'&&!i)slab(4,H-3.3,W-8,1.4,'#0d1d32');
 }
}
function mark(x,y,s){
 ctx.save();ctx.translate(x,y);ctx.scale(s/36,s/36);
 p('M-16 0L-8 -13.6H8L16 0 8 13.6H-8Z',a(blue,.55),1.3,a(blue,.075));
 rosette(0,0,18.1,-.48,a(cyan,.9),1.5);
 star(0,0,11.8,mint);star(0,0,5.6,ice);orb(11,-9,2.15,sand);ctx.restore()
}
function farfield(x,y,r,col,seed){
 let z=seed+3;const rn=()=>((z=(z*1664525+1013904223)>>>0)/4294967296);
 ctx.save();ctx.beginPath();ctx.rect(x-r*1.65,0,r*3.1,H);ctx.clip();
 beam(x,y,r*1.4,a(col,.16));
 for(let q=0;q<45;q++)orb(x+(rn()-.5)*r*3.1,rn()*H,rn()*.75+.15,a(ice,.1+rn()*.6));
 ctx.translate(x,y);ctx.rotate(-.27);
 for(let i=1;i<=3;i++)rosette(0,0,r*(.39+i*.32),0,a(col,.24+i*.06),.72)
 const radius=r*.56;orb(0,0,radius,gradient(-radius,-radius*.6,radius*.19,radius,mix(col,ice,.28),mix(ink,col,.36),'#0a1429','#0d192b'));
 ctx.save();ctx.beginPath();ctx.arc(0,0,radius,0,2*Math.PI);ctx.clip();
 for(let j=0;j<20;j++){let v=rn()*r-r*.5;line(-radius,v,radius,v,a(ice,rn()*.1),rn()*2+.25)}ctx.restore();
 ctx.beginPath();ctx.arc(0,0,radius,2.83,5.77);ctx.lineWidth=1.1;ctx.strokeStyle=a(col,.8);ctx.stroke();
 ctx.beginPath();ctx.ellipse(0,0,r*1.27,r*.24,0,0,Math.PI);ctx.lineWidth=1;ctx.strokeStyle=a(ice,.72);ctx.stroke();
 star(-r*1.03,-.39*r,3.8,sand);orb(r*.87,-.25*r,r*.055,col);
 ctx.restore();
}
function banner(typ,num){
 const col=typ===''?(cat[num]||blue):accents[(num+(typ==='p'?3:1))%5];
 // Every editor heading already includes its own native game icon in the GUI.
 box(.5,.5,W-1,H-1,5,gradient(0,0,0,H,mix('#10213a',col,.1),'#101f34'),mix(ink,col,.36),.9);
 ctx.save();ctx.clip();farfield(W-32,H*.74,19,col,num);
 beam(17,19,30,a(col,.14));ctx.restore();
 box(8,5,30,30,6,a(ink,.52),a(col,.55),.85);if(!typ&&!nativeSections.has(num))icon(nav[num],23,20,20.5,col,ice);
 line(43,10,43,30,a(col,.54),.9);
 line(2,7,2,H-7,col,1.5)
}
function surface(k,i){
 if(k==='panel'){
   box(.5,.5,W-1,H-1,7.5,gradient(0,0,0,H,'#0e2035','#091627','#081222'),'#598097');
   box(3,3,W-6,H-6,5,null,'#223b54',1);
   for(let j of [1,-1])for(let q of [1,-1]){
     ctx.save();ctx.translate(j===1?0:W,q===1?0:H);ctx.scale(j,q)
     p('M1 18 V8 Q1 1 8 1 H21',q===1&&j===1?cyan:'#75a9c5',1.64);
     line(24,1,29,1,blue,1.3);ctx.restore()
   }
 }else if(k==='band'||k==='frame'){
   box(.5,.5,W-1,H-1,5,'#0a1527','#273d54');line(6,1.4,W-6,1.4,'#355d73',.85)
 }else if(k==='group'){
   box(.5,.5,W-1,H-1,5,'#12253a76','#263a52cd',.82);
 }else if(k==='card'||k==='field'){
   let isField=k==='field';
   box(.5,.5,W-1,H-1,5,isField?'#080f20':gradient(0,0,0,H,'#172e46','#102137'),isField?'#578cab':'#304c67');
   if(isField)line(7,H-2,W-7,H-2,a(cyan,.65),1);
 }else if(k==='decor'){farfield(121,23,39,'#70bcef',46);
 }else if(k==='logo')mark(15,15,30);
 else if(k==='toggle'){
   box(1,1,W-2,H-2,7,gradient(0,0,0,H,i===1?'#317584':'#163c52','#0c1d32'),i?ice:'#4d9dab',1.2);
   mark(24,24,i===2?32:38);
 }else if(k==='handle'){
   box(1,1,W-2,H-2,8,gradient(0,0,0,H,'#182c43','#0b1c2f'),'#53748b',1.2);
   for(let x of [10,14])for(let y of [19,24,29,34])orb(x,y,1.05,'#7da7bc');
   ctx.textBaseline='middle';ctx.font='16px DTP';ctx.fillStyle=ice;ctx.fillText('DEBUG',23,27,51);
   ctx.fillStyle=cyan;ctx.fillText('TOOLPACK',79,27,75);line(7,3,38,3,cyan,1)
 }else if(k.startsWith('ico'))icon(nav[+k.slice(3)],W/2,H/2,H*.9,cyan,sand);
 else if(k.startsWith('badge_')){
    const isA=k.endsWith('a'),c=isA?sand:blue;
    box(.6,.6,W-1.2,H-1.2,6,a(c,.12),a(c,.7));
    ctx.textBaseline='middle';ctx.textAlign='center';ctx.font='17px DTP';ctx.fillStyle=c;ctx.fillText(isA?'A':'B',W/2,H*.54)
 }else if(k==='accent'){box(0,0,W,H,1.5,cyan)}
 else if(k==='divider'){slab(0,0,W,1,'#33526b')}
 else if(k.startsWith('res_')){
   let c=({idle:'#80a0c1',ok:mint,bad:red,warn:sand})[k.slice(4)];
   box(.5,.5,W-1,H-1,4,mix(ink,c,.072),a(c,.45));box(1.3,5,2.5,H-10,1,c)
 }else if(k==='sg'||k==='sy'){
   const c=k==='sg'?mint:sand;
   box(1,1,W-2,H-2,4.6,a(c,.04),a(c,.91),1.95);
   line(3,4,3,H-4,c,1.5);line(W-9,3,W-4,3,c,1)
 }else if(k==='sr'){
   orb(8.5,8.5,7.5,'#a42543');orb(8.5,8.5,7.48,'#ffb2b5',true,.95);
   line(8.5,4.4,8.5,9.3,'#ffffff',2.1);orb(8.5,12.3,1.08,'#ffffff');
 }else throw Error(k)
}

let total=0,before=0,after=0;
g=g.replace(/^\t(?:spriteType|corneredTileSpriteType) = \{\n\t\tname = "GFX_dtp_(\w+)"([\s\S]*?)^\t\}/gm,(block,k,raw)=>{
 const rel=raw.match(/textureFile = "(gfx\/interface\/dtp\/[^/]+\.dds)"/i);
 if(!rel||k==='label')return block;
 const file=path.join(root,rel[1]);
 const n=Number((raw.match(/noOfFrames = (\d+)/)||['','1'])[1]);
 let draw=i=>surface(k,i);
 const z=k.match(/^([ep]?)banner_(\d+)$/),v=k.match(/^(nav|tile)(\d+)(_on)?$/),r=k.match(/^ib_(\w+?)_(.+)$/);
 if(z){
   W=160;H=40;draw=i=>banner(z[1],+z[2]);
   block=block.replace('spriteType = {','corneredTileSpriteType = {');
   if (!block.includes('borderSize'))block=block.replace('effectFile =','borderSize = { x = 68 y = 8 }\n\t\teffectFile =')
 }else if(v){
   W=92;H=v[1]==='nav'?30:46;draw=i=>regular(v[3]?'on':'n',i,+v[2],v[1]);
 }else if(r){
   W=68;H=30;draw=i=>regular(r[1],i,nativeItems.has(r[2])?null:r[2]);
 }else if(/^btn|^tab/.test(k)){
   W=42;H=30;const kind=({btn:'n',tab:'n',btn_go:'go',btn_on:'on',tab_on:'on',btn_danger:'dng',btn_warn:'warn',btn_win:'win',btn_key:'key'})[k];
   draw=i=>regular(kind,i,null,k==='btn_key'?'key':'normal')
 }else if(/^ednav/.test(k)){
   W=88;H=30;draw=i=>regular(k.endsWith('_on')?'on':'n',i,null,'ednav')
 }else if(k==='ec'||k==='ecl'){
   W=98;H=38;draw=i=>regular('n',i,null,k);
 }else {
   [W,H]=({card:[40,40],band:[48,48],frame:[48,48],field:[44,34],panel:[88,88],toggle:[48,48],handle:[210,52],
   badge_a:[28,28],badge_b:[28,28],logo:[30,30],decor:[180,90],divider:[24,2],accent:[4,20],group:[36,36],
   sy:[36,36],sg:[36,36],sr:[17,17]})[k]||(k.startsWith('ico')?[30,30]:k.startsWith('res_')?[52,36]:[]);
 }
 assert(W&&H,k);const dst=createCanvas(n*W,H);const out=dst.getContext('2d');out.imageSmoothingQuality='high';
 for(let i=0;i<n;i++){
   let sc=4;const tile=createCanvas(sc*W,sc*H);
   ctx=tile.getContext('2d');ctx.scale(sc,sc);ctx.lineCap='round';ctx.lineJoin='round';draw(i);
   out.drawImage(tile,0,0,tile.width,tile.height,i*W,0,W,H)
 }
 total++;before+=fs.statSync(file).size;after+=saveDDS(file,dst);
 return block
});
assert.equal(total,224);
fs.writeFileSync(fp,g);console.log('Rebuilt DDS',total,'original bytes',before,'current bytes',after);

// GM announcements and Senate controls live in their own sprite file.
// Only the interface DDS are redrawn. Full event pictures are kept intact.
Object.assign(glyphs,{
 pause:'M7 4H10V20H7Z M14 4H17V20H14Z',
 save:'M3 3H17L21 7V21H3Z M7 3V10H16V3 M7 21V14H17V21 M13 5V7',
 mic:'M9 5Q9 1 12 1T15 5V11Q15 15 12 15T9 11Z M5 10Q5 18 12 18T19 10 M12 18V22 M9 22H15',
 check:'M3 12L9 18 21 5',
 reject:'M5 5L19 19 M19 5L5 19',
 stop:'M8 3H16L21 8V16L16 21H8L3 16V8Z M8 12H16',
 minus:'M4 12H20',
 infinity:'M12 12Q18 2 21 9Q24 16 18 17C13 17 10 7 6 7Q0 8 3 15Q6 22 12 12Z',
});
const ann='n.pause go.save go.swords warn.shield warn.warn warn.clock n.jump dng.flag win.gavel n.mic go.ballot win.handshake dng.storm warn.leader go.leader n.check'.split(' ');
const senate={pass:'go.check',reject:'dng.reject',join:'win.people',a_in:'go.gate',a_out:'warn.gate_closed',c_in:'go.gavel',c_out:'warn.gavel',c_perm:'go.key',c_unperm:'warn.unlock',sz_p:'go.plus',sz_m:'warn.minus',veto1:'go.stop',veto0:'warn.stop',em1:'go.storm',em0:'warn.storm',cus1:'go.shield',cus0:'warn.shield',cus_t:'n.clock',cus_inf:'win.infinity',emp1:'go.crown',emp0:'warn.crown',auth_p:'go.plus',auth_m:'warn.minus',ecc1:'go.ballot',ecc0:'warn.ballot',gdf1:'go.fleet',gdf0:'dng.fleet'};
const exp=fs.readFileSync(path.join(root,'interface/dtp_announce.gfx'),'utf8');
for(const mt of exp.matchAll(/name = "GFX_dtp_(ann|si)_(\w+)"\s+textureFile = "(gfx\/interface\/dtp\/[^"]+.dds)"/g)){
 const [type,key]=(mt[1]==='ann'?ann[+mt[2]-1101]:senate[mt[2]]).split('.');
 assert(glyphs[key],key);
 W=80;H=30;
 const stamp=createCanvas(W*3,H),cx=stamp.getContext('2d');
 for(let i=0;i<3;i++){
    const tile=createCanvas(W*4,H*4);ctx=tile.getContext('2d');ctx.scale(4,4);
    ctx.lineJoin='round';ctx.lineCap='round';regular(type,i,key);
    cx.drawImage(tile,0,0,tile.width,tile.height,W*i,0,W,H)
 }
 const dst=path.join(root,mt[3]);before+=fs.statSync(dst).size;
 after+=saveDDS(dst,stamp);total++;
}
assert.equal(total,267);console.log('Total DDS rebuilt',total,'original bytes',before,'current bytes',after);

