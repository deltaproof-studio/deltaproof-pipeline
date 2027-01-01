const {createCanvas,GlobalFonts,loadImage}=require('@napi-rs/canvas');
const fs=require('fs'),path=require('path'),{spawn}=require('child_process'),{once}=require('events');
const root=__dirname, data=require('./storyboard.json');
const BRAND=require('../../brand/deltaproof-brand-tokens.json');
const LOGO_PATH=path.join(root,'../../brand',BRAND.youtube_assets.profile_picture||'deltaproof-logo-800x800.png');
const pi=Math.PI,T=pi*2,clamp=t=>Math.min(1,Math.max(0,t)),ease=t=>clamp(t)**2*(3-2*clamp(t)),mix=(a,b,p)=>a+(b-a)*p;
const mint=BRAND.colors.accent_mint,cobalt=BRAND.colors.primary_cobalt,red='#EF4444',gold=BRAND.colors.alert_amber,ice=BRAND.colors.text_primary,blue=BRAND.colors.primary_sky,grey=BRAND.colors.text_muted,ink=BRAND.colors.bg_obsidian,surface=BRAND.colors.bg_surface,gridLine=BRAND.colors.grid_line;
let brandLogo=null;
function drawBrandMark(x,y,size,showWordmark=true,align='left',textSize=28){
 g.font='bold '+textSize+'px "'+font+'"';
 const dW=g.measureText('Delta').width, pW=g.measureText('Proof').width;
 const totalW=showWordmark?(size+12+dW+pW):size;
 const startX=align==='center'?(x-totalW/2):x;
 if(brandLogo){g.save();g.beginPath();g.arc(startX+size/2,y,size/2,0,T);g.clip();g.drawImage(brandLogo,startX,y-size/2,size,size);g.restore()}
 if(showWordmark){
  text('Delta',startX+size+12,y,textSize,ice,'left',W,font,true);
  text('Proof',startX+size+12+dW,y,textSize,blue,'left',W,font,true);
 }
}
let font='DejaVu Sans',mono='DejaVu Sans Mono';
if(process.platform==='win32'){font='Arial';mono='Consolas'}
let g,W,H,vertical,canvas;
function init(w,h){W=w;H=h;vertical=h>w;canvas=createCanvas(w,h);g=canvas.getContext('2d')}
function text(s,x,y,size,color=ice,align='left',width=W,face=font,bold=true){
 g.font=(bold?'bold ':'')+size+'px "'+face+'"';g.fillStyle=color;g.textAlign=align;g.textBaseline='middle';g.fillText(String(s),x,y,width)
}
function box(x,y,w,h,c,r=0){g.fillStyle=c;g.beginPath();g.roundRect(x,y,w,h,r);g.fill()}
function line(x,y,a,b,c,w=2){g.strokeStyle=c;g.lineWidth=w;g.beginPath();g.moveTo(x,y);g.lineTo(a,b);g.stroke()}
function arc(x,y,r,c,w=2,a=0,b=T){g.beginPath();g.arc(x,y,r,a,b);g.strokeStyle=c;g.lineWidth=w;g.stroke()}
function dot(x,y,r,c){g.fillStyle=c;g.beginPath();g.arc(x,y,r,0,T);g.fill()}
function glow(x,y,r,c){let l=g.createRadialGradient(x,y,0,x,y,r);l.addColorStop(0,c);l.addColorStop(1,c.slice(0,7)+'00');box(x-r,y-r,r*2,r*2,l)}
function gradient(x,y,a,b,c,d){let l=g.createLinearGradient(x,y,a,b);l.addColorStop(0,c);l.addColorStop(1,d);return l}
function arrow(x,y,a,b,c,w=5){line(x,y,a,b,c,w);g.save();g.translate(a,b);g.rotate(Math.atan2(b-y,a-x));line(0,0,-w*3,-w*2,c,w);line(0,0,-w*3,w*2,c,w);g.restore()}
function tag(s,x,y,c=mint,size=32){text(s,x,y,size,c,'left',W-120,mono)}
const cache=new Map();
function cached(key,w,h,draw){
 if(!cache.has(key)){let main=g,c=createCanvas(w,h);g=c.getContext('2d');draw();g=main;cache.set(key,c)}
 return cache.get(key)
}
function city(){
 return cached('city'+W,W,H,()=>{
 box(0,0,W,H,gradient(0,0,W,H,surface,ink));
 let seed=2837,rand=()=>((seed=seed*16807%2147483647)/2147483647);
 g.save();g.translate(W/2,H/2);g.rotate(-.28);
 for(let y=-1400;y<1400;y+=170)for(let x=-1500;x<1500;x+=230){
 box(x,y,218,158,'#112237',10);box(x+5,y+5,208,148,'#0a1729',8);
 for(let j=0;j<5;j++){let a=x+12+rand()*116,b=y+10+rand()*78,w=32+rand()*55,h=25+rand()*36;
 box(a+4,b+8,w,h,'#030915',3);box(a,b,w,h,'#162b40',2);box(a+3,b+3,w-6,h-6,'#102338',1);
 for(let k=0;k<5;k++)if(rand()<.5)box(a+k*6,b+h-2,3,2,rand()<.4?'#ffb359':'#62acff')}
 if(rand()<.4)glow(x,y,43,'#ffc46435')
 }
 g.restore();box(0,0,W,H,'#070D19A6');glow(W*.7,H*.5,H*.7,cobalt+'33');
 })
}
function car(x,y,a,len,c,brake=false){
 const sprite=cached(c+brake,240,132,()=>{
 g.save();g.translate(120,66);
 box(-77,-32,162,80,'#020917b0',23);
 for(let i of [-1,1]){
 box(-62,i*34-6,28,12,'#02070d',5);box(39,i*34-6,28,12,'#02070d',5);
 glow(83,22*i,34,'#b4e6ff60');glow(-78,i*23,brake?42:19,brake?'#ff291de0':'#f7372988')}
 box(-82,-37,164,74,gradient(0,-37,0,37,ice,c),20);
 box(-79,-33,158,66,c,17);box(-55,-31,96,62,'#071a30',16);
 box(-35,-29,51,58,gradient(0,-29,0,29,ice,c),11);
 box(22,-24,13,48,'#234359',6);box(-52,-21,10,42,'#19324c',4);
 for(let i of [-1,1]){box(73,22*i-9,7,18,'#fffbcb',3);box(-82,22*i-10,8,20,brake?'#ffdc82':'#ff382b',3)}
 line(48,-24,67,-20,'#ffffffaa',3);g.restore()
 });
 g.save();g.translate(x,y);g.rotate(a);g.drawImage(sprite,-len*.732,-len*.403,len*1.464,len*.806);g.restore()
}
function run(A,B,T,vmax,control,L=230){
let n=22,D=L/n,dt=.05,x=Array.from({length:n},(_,i)=>i*D),v=x.map(()=>0),min=100,snap=[],trace=[],base=0
while((1.5+base*T)/Math.sqrt(1-(base/vmax)**4)<D-4.3)base+=.001
v.fill(base)
for(let t=0;t<240;t++){
for(let j=0;j<20;j++){
let u=t+j*.05
let a=x.map((d,i)=>{let gap=x[(i+1)%n]+(i==n-1?L:0)-d-4.3;min=Math.min(min,gap)
let speed=v[i],dv=speed-v[(i+1)%n],safe=1.5+Math.max(0,speed*T+speed*dv/(2*Math.sqrt(A*B)))
let acc=A*(1-(speed/vmax)**4-(safe/gap)**2)
if(i===0&&u>=7&&u<8.5)return -1.5
if(control&&i===11&&t>=120) return Math.min(acc+.65,Math.max(-1,Math.min(1,(base*.83-speed)*.6+.035*(gap-6))))
return acc})
if(j%2===0)snap.push({x:x.slice(),v:v.slice()});x=x.map((d,i)=>d+v[i]*dt)
v=v.map((s,i)=>Math.max(0,s+a[i]*dt))
}
trace.push([Math.min(...v),Math.max(...v),v.reduce((a,b)=>a+b)/n])
}
return snap}
const flights=[false,true].map(c=>run(1.15,2,.9,13,c));
flights.push(run(1.15,2,.9,13,false,450));
const snap=(time,k=0)=>flights[k][Math.min(2399,Math.max(0,Math.floor(time*10)))];
const avg=v=>v.reduce((a,b)=>a+b,0)/v.length;
const mph=v=>v*2.236936;
const hue=v=>v<1.8?red:v<3.1?gold:mint;
const clock=t=>Math.floor(t/60)+':'+String(Math.floor(t%60)).padStart(2,'0');
function track(x,y,r,time,k=0,mode='speed',rot=0){
 const f=snap(time,k);let n=Math.floor(time*10),a=clamp(time*10-n),next=snap(time+.1,k);
 g.save();g.translate(x,y);g.rotate(rot);g.scale(r/360,r/360);
 const road=cached('road',910,910,()=>{
 g.save();g.translate(455,455);dot(0,0,405,'#051427ed');arc(0,0,360,'#020815',104);arc(0,0,360,'#536a7d',94);arc(0,0,360,'#1d3043',87);
 g.setLineDash([13,12]);arc(0,0,395,'#afbecb99',2);arc(0,0,325,'#afbecb99',2);g.setLineDash([]);
 for(let i=0;i<120;i++){g.rotate(T/120);line(415,0,i%10?420:431,0,i%10?'#829cb555':blue,2)}
 for(let i=0;i<12;i++){g.rotate(T/12);glow(405,0,42,'#ffb04435');dot(405,0,3,'#ffd089')}
 arc(0,0,287,'#37546b',2);glow(0,0,285,'#14456466');g.restore()
 });g.drawImage(road,-455,-455);
 for(let i=0;i<22;i++){
 let phase=mix(f.x[i],next.x[i],a)*T/230-pi/2,xx=Math.cos(phase)*360,yy=Math.sin(phase)*360;
 let c=k&&i===11?gold:mode==='follow'&&i===0?ice:hue(f.v[i]);
 if(c===ice||c===gold&&k&&i===11){glow(xx,yy,84,c+'94');arc(xx,yy,42,c,3)}
 if(f.v[i]<1.8)glow(xx,yy,60,'#ff382d8a');
 if(mode==='dots')dot(xx,yy,14,i===0?ice:c);else car(xx,yy,phase+pi/2,42,c,f.v[i]<2.4)
 }
 g.restore()
}
function ringLabel(x,y,r,s,sub,c=ice){text(s,x,y-r*.04,r*.26,c,'center',r*1.36);text(sub,x,y+r*.245,r*.138,ice,'center',r*1.58,mono)}
function cover(v){
 init(v?1080:1280,v?1920:720);g.drawImage(city(),0,0);
 const x=v?540:920,y=v?1090:370,r=v?398:309;
 track(x,y,r,218,0,'follow',.35);
 text('?',x,y-8,r*.94,ice,'center');
 const a=v?90:56,b=v?168:122;
 drawBrandMark(a,b,v?46:42,true,'left',v?32:28);
 text('WHO',a,b+120,v?154:141,ice);
 text('STOPPED',a,b+258,v?158:124,red,'left',v?910:506);
 text('TRAFFIC?',a,b+388,v?154:124,ice,'left',v?910:518);
 let f=snap(218),idx=f.v.findIndex(z=>z<.2),p=f.x[idx]*T/230-pi/2+.35;
 arrow(x+r*.54*Math.cos(p),y+r*.54*Math.sin(p),x+r*.86*Math.cos(p),y+r*.86*Math.sin(p),gold,10);
 fs.writeFileSync(path.join(root,v?'cover-vertical.png':'cover.png'),canvas.toBuffer('image/png'))
}
function highway(y,count,t,style){
 const z=style==='street'?1:1.28,lanes=style==='street'?3:1;
 const h=lanes*130*z;
 box(-4,y-h/2-17,W+8,h+34,'#030818');box(-4,y-h/2-6,W+8,h+12,'#536a7c');box(-4,y-h/2,W+8,h,'#19293e');
 for(let i=1;i<lanes;i++){g.setLineDash([50,34]);line(0,y-h/2+i*130,W,y-h/2+i*130,'#718493',4);g.setLineDash([])}
 for(let x=0;x<W+240;x+=240){let u=x-(style==='street'?t*80%240:0);for(let l of [-1,1]){glow(u,y+l*(h/2+14),77,'#ffbf5144');box(u,y+l*(h/2+14),15,5,'#ffc761',2)}}
 if(style==='street'){
 for(let i=0;i<3;i++)for(let j=0;j<11;j++){
 let a=(j*243+i*57+80*t+Math.sin(i+j)*24)%2580-300,b=y+130*(i-1);
 let braking=Math.sin(j*.7+i*.25+t*.86)>.02;
 car(a,b,0,166,braking?red:[grey,ice,blue][(i+j)%3],braking)
 }
 }
}
function flat(t,y,mode,k=0){
 highway(y,1,0,'single');
 const f=snap(t,k),next=snap(t+.1,k),length=k===2?450:230;
 for(let i=0;i<22;i++){
 let u=mix(f.x[i],next.x[i],(t*10)%1)%length*W/length;
 for(let x of [u,u-W,u+W]){
 if(x< -60||x>W+60)continue;
 if(f.v[i]<1.6)glow(x,y,90,'#ff3a3266');
 car(x,y,0,k===2?18:36,i===0?ice:hue(f.v[i]),f.v[i]<2)
 if(!i&&mode){arc(x,y,33,ice,3);line(x,y-34,x,y-88,ice,2)}
 }}
}
function big(title,number,label,c=mint,x=106,y=406,w=755){
 tag(title,x,y-112,c);text(number,x-5,y,106,ice,'left',w);text(label,x,y+104,41,grey,'left',w,font,false)
}
function graph(s,p,y,c,x=106,w=675){
 let start=Math.max(0,p-55),v=snap(p,s).v,pts=flights[s];
 for(let i=0;i<4;i++)line(x,y-i*54,x+w,y-i*54,'#425269',1);
 for(let k of [0,1,2]){
 let col=[red,mint,blue][k];
 g.beginPath();
 for(let i=0;i<=140;i++){
 let vs=pts[Math.min(2399,Math.floor(mix(start,p,i/140)*10))].v,n=mph(k===0?Math.min(...vs):k===1?avg(vs):Math.max(...vs));
 g.lineTo(x+w*i/140,y-n*7)
 }
 g.strokeStyle=col;g.lineWidth=k===1?6:3;g.stroke()
 }
 tag('MIN',x,y+42,red,32);tag('AVERAGE',x+102,y+42,mint,32);tag('MAX',x+310,y+42,blue,32);tag('MPH',x+w-62,y+42,grey,20)
}
function speedView(t,k,headline,mode='follow'){
 const v=snap(t,k).v;
 track(1364,511,352,t,k,mode);
 ringLabel(1364,511,352,clock(t),'MODEL TIME');
 big('MODEL  /  '+headline,(mph(Math.min(...v))).toFixed(1)+' mph','Slowest car',mint);
 graph(k,t,801,mint)
}
function compare(t,isResult,p){
 const a=vertical?[[527,603],[527,1198]]:[[507,540],[1413,540]];
 const r=vertical?206:300;
 for(let k=0;k<2;k++){
 const [x,y]=a[k];let v=snap(t,k).v;
 track(x,y,r,t,k);
 let end=isResult&&p>.47;
 ringLabel(x,y,r,(end?[8.2,10.5][k]:mph(avg(v))).toFixed(1),end?'AVG MPH':'MPH NOW',k?gold:ice);
 text(k?'One steady car':'Ordinary following',x,y-r*1.29,vertical?44:44,k?gold:ice,'center');
 if(isResult&&p>.7&&!vertical)text('Peak now   '+mph(Math.max(...v)).toFixed(1)+' mph',x,y+r*1.29,30,blue,'center',690,mono)
 }
 if(!vertical)line(960,200,960,888,'#34485f',2);
 if(isResult&&p>.47)text('FINAL 20 SECONDS',vertical?528:960,vertical?885:128,vertical?32:33,mint,'center',650,mono)

}
function heatmap(p){
 const x=188,y=255,w=1540,h=607;
 const img=cached('map',w,h,()=>{
 box(0,0,w,h,'#08162a');
 for(let i=0;i<2400;i+=3){
 let f=flights[0][i];for(let j=0;j<22;j++){
 let px=f.x[j]%230*w/230,py=i*h/2400;
 if(f.v[j]<1.8)box(px,py,18,5,red);
 else if(f.v[j]<3.1)box(px,py,10,3,gold);
 else if(j%5===0)box(px,py,9,3,'#3a9e99');
 }
 }});
 let q=clamp(.04+p*1.67);
 g.save();g.beginPath();g.rect(x,y,w,h*q);g.clip();g.drawImage(img,x,y);g.restore();
 for(let i=0;i<5;i++){text(i+':00',x-24,y+i*h/4,36,grey,'right',140,mono);line(x,y+i*h/4,x+w,y+i*h/4,'#75869b66',1)}
 text('Cars move forward',x,167,53);arrow(800,167,1460,167,mint,6);
 line(x,y+h*q,x+w,y+h*q,ice,3);
 if(p>.63){let z=(p-.63)/.37;let a=Math.floor(1700+z*680),f=flights[0][a],j=f.v.indexOf(Math.min(...f.v)),xx=x+w*(f.x[j]%230)/230,yy=y+h*a/2400;glow(xx,yy,90,'#ff7e4d8a');arc(xx,yy,32,ice,4)}
 tag('SAMPLE CARS',x,901,mint,34);tag('SLOWING',x+342,901,gold,34);tag('CRAWLING',x+624,901,red,34);if(p>.6){tag('JAM',1633,901,red,34);arrow(1595,901,1272,901,red,7)}
}
function gapScene(p,style){
 const example=style==='numbers',buffer=style==='buffer';
 if(buffer){
 const z=clamp(p*1.14),u=clamp((z-.62)/.38);
 for(let k=0;k<2;k++){
 let y=k?758:385;highway(y,1,0,'single');
 tag(k?'02   /   STEADY APPROACH':'01   /   BRAKE AND WAIT',100,y-142,k?mint:red,30);
 for(let j=0;j<4;j++)car(1240+j*210+440*u*u,y,0,158,u>.14?mint:red,!u);
 let carX=k?135+1290*z:135+898*ease(z/.46)+392*u*u;
 car(carX,y,0,158,k?mint:gold,!k&&z>.45&&z<.63);
 car(carX-236,y,0,158,ice,!k&&z>.47&&z<.65);
 }
 return
 }
 let frac=clamp((p-.22)/.33),gap=example?775-284*frac+172*ease((p-.71)/.29):710-380*ease(p*1.6)+300*ease((p-.64)/.35);
 let end=1535,start=end-gap;
 highway(643,1,0,'single');car(end,643,0,193,mint);car(start,643,0,193,gold,frac>.85);
 if(!example)for(let i=1;i<=4;i++)car(start-i*239,643,0,187,grey,true);
 arrow(start+101,509,end-102,509,ice,4);arrow(end-102,509,start+101,509,ice,4);
 text(example?(p<.71?'30 mph':'Below 20 mph'):'Following car',start,804,39,gold,'center');
 text(example?'20 mph':'Lead car',end,804,39,mint,'center');
 if(example){big('ONE SECOND AT A 10 MPH DIFFERENCE', (p<.71?(14.667*frac).toFixed(1)+' ft':'Regain space'),p<.71?'Gap lost':'Slow down more than the lead car',gold,109,281,1150)}
 else {text('Who gets the open space?',110,254,85,ice);tag('WATCH THE GOLD CAR',115,358,gold)}
}
function scene(s,p,t){
 const id=s.id;
 g.drawImage(city(),0,0);
 if(id==='commute'){
 highway(580,3,t,'street');text(p<.4?'Crash ahead?':p<.7?'Lane closed?':'Nothing there.',105,236,96,ice);
 }else if(id==='cold'||id==='wave'||id==='end'){
 let tm=170+p*66;
 if(id==='wave'&&p>.82){
 flat(tm,555,true);arrow(145,294,842,294,mint,7);arrow(1700,806,1077,806,red,7);
 text('Cars',150,207,56);text('Traffic jam',1699,869,53,red,'right')
 }else{
 track(1344,524,351+10*Math.sin(p*4),tm,0,id==='wave'&&p>.18?'dots':'follow');
 if(id==='end'){
  if(brandLogo){g.save();g.beginPath();g.arc(1344,474,104,0,T);g.clip();g.drawImage(brandLogo,1344-104,474-104,208,208);g.restore()}
  text(BRAND.handle,1344,626,42,ice,'center',420,mono);
 }else{
  ringLabel(1344,524,340,id==='cold'?'22':'↻',id==='cold'?'CARS':'DIRECTION');
 }
 let a=id==='cold'?['One tap.','A full stop.','Nearly 3 minutes later.']:id==='end'?['You went','one way.','The jam went the other.']:['One road.','Two motions.','Follow the white dot.'];
 if(id==='end')drawBrandMark(102,283,38,true,'left',28);else tag('THE PHANTOM JAM',102,283,mint);
 text(a[0],94,413,111,ice,'left',777);text(a[1],94,543,111,p>.25?red:ice,'left',798);text(a[2],102,685,48,grey,'left',799);
 tag('CARS',110,789,mint,35);arrow(274,789,274+470*(.22+.78*ease(p*3)),789,mint,6);tag('JAM',657,865,red,35);arrow(610,865,610-488*(.22+.78*ease(p*3)),865,red,6)
 }
 }else if(id==='experiment'||id==='field'){
 let japan=id==='experiment',tm=japan?mix(0,224,p**1.65):p<.64?mix(48,183,p/.64):mix(120,224,(p-.64)/.36);
 let x=vertical?540:1351,y=vertical?893:529,r=vertical?374:351;
 track(x,y,r,tm,japan||p<.64?0:1,'speed',p*.3);
 ringLabel(x,y,r,'22','VEHICLES');
 let index=japan?(p<.21?0:p<.45?1:p<.74?2:3):(p<.50?0:p<.64?1:p<.85?2:3),labels=japan?['Japan','230 meters','~19 mph','A jam forms']:['Experiment C','161 seconds','218 seconds','Wave fades'],sub=japan?['A road with no exits','Around the circle','Requested pace','No obstacle required']:['One controlled vehicle','A wave appears','Controller switched on','Less stop-and-go traffic'];
 if(vertical){text(labels[index],540,360,78,ice,'center',940);text(sub[index],540,1382,44,mint,'center',940)}
 else{big(japan?'JAPAN    /    2008':'FIELD TRIAL    /    2018',labels[index],sub[index],gold,104,459,767);tag('ILLUSTRATION',108,764,grey,29)}
 tag(japan?'SUGIYAMA ET AL.  /  2008':'STERN ET AL.  /  2018',vertical?164:106,vertical?1450:821,ice,vertical?39:30)
 }else if(id==='line'){
 let tm=181+50*p;flat(tm,538,true);
 text('Cars travel forward',108,217,68);arrow(114,322,1720,322,mint,8);
 text('The jam travels backward',1755,867,64,red,'right');arrow(1744,757,141,757,red,8);
 }else if(['space','numbers','buffer'].includes(id))gapScene(p,id);
 else if(id==='amplify'||id==='limits'){
 let y=380;tag(id==='limits'?'A REAL BOTTLENECK':'WHEN THE RIPPLE GROWS',101,166,gold);
 flat(30+p*207,y,true);flat(30+p*207,774,false,id==='amplify'?2:0);
 if(id==='limits'){
 box(1042,692,910,166,'#121e30');
 for(let i=0;i<12;i++)line(1066+i*84,708,1130+i*84,837,'#F4AD43',12);
 text('Lane closed',1122,593,52,gold)
 }else{text('Below: same tap, nearly twice the road',110,601,52)}
 }else if(id==='model'){
 let idx=Math.min(2,Math.floor(3*p));
 const xx=480+140*Math.sin(p*5);
 highway(660,1,0,'single');car(xx,660,0,208,gold);car(1430,660,0,208,ice);
 arrow(xx+140,660,1300,660,mint,5);
 tag('INTELLIGENT DRIVER MODEL   /   20 UPDATES PER SECOND',112,214,mint);
 text(['How fast am I going?','How big is the gap?','Am I closing in?'][idx],106,364,95,ice);
 for(let j=0;j<3;j++)text(['01   Speed','02   Gap','03   Closing speed'][j],109+j*561,846,40,j===idx?mint:grey)
 }else if(id==='pulse')speedView(mix(0,26,p),0,'BRAKE TAP AT 0:07');
 else if(id==='clock')speedView(p<.24?mix(26,40,p/.24):p<.48?mix(40,120,(p-.24)/.24):p<.71?mix(120,164,(p-.48)/.23):mix(164,180,(p-.71)/.29),0,'FIRST STOP AT 2:44');
 else if(id==='map')heatmap(p);
 else if(id==='question'){
 track(960,518,355,175+p*24,1,'speed',p*.4);ringLabel(960,518,355,'1 of 22','YOUR CHOICE',gold);
 text('Speed up?',97,504,65,ice);text('Slow down?',1822,504,65,ice,'right')
 }else if(id==='fork')compare(120+7*p,false,p);
 else if(id==='race')compare(127+92*p,false,p);
 else if(id==='result')compare(219+20*p,true,p);
}
function captions(words,t){
 let i=words.findIndex(w=>w.end>=t);
 if(i<0||words[i].start>t+.36)return;
 const size=vertical?46:43,limit=vertical?5:8,at=Math.floor(i/limit)*limit;
 let group=words.slice(at,at+limit),txt=group.map(w=>w.word).join(' ');
 g.font='bold '+size+'px "'+font+'"';
 let width=g.measureText(txt).width,k=Math.min(1,(vertical?875:1640)/width);
 g.save();g.translate(vertical?508:960,vertical?1585:989);g.scale(k,1);box(-width/2-24,-42,width+48,82,'#030b18ed',20);
 let x=-width/2;
 group.forEach((w,j)=>{text(w.word,x,0,size,at+j===i?gold:ice);x+=g.measureText(w.word+' ').width});
 g.restore()
}
function draw(s,p,t,index,total,props,elapsed){
 g.save();
 const z=vertical?1:1+.027*Math.sin(p*pi)**2;
 g.translate(W/2,H/2);g.scale(z,z);g.translate(-W/2,-H/2);
 scene(s,p,t);g.restore();
 if(vertical){
 g.font='bold 30px "'+font+'"';drawBrandMark(540,126,42,true,'center',30);
 text(props.hookHeadline,529,192,53,ice,'center',886)
 }else{
 box(0,0,W,112,gradient(0,0,0,112,'#070D19FC','#070D1900'));
 drawBrandMark(86,60,40,true,'left',30);text(String(index+1).padStart(2,'0')+'   /   '+s.title.toUpperCase(),1830,60,29,ice,'right',1230,mono)
 }
 captions(props.words||[],elapsed);
 box(0,H-7,W,7,'#263749');box(0,H-7,W*(index+p)/total,7,mint);
 if(t<.35&&index>0){let width=18+70*(1-t/.35);box(W*t/.35-width,0,width,H,'#8ffff054')}
}
function previews(){
 for(let [i,s] of data.scenes.entries()){
 for(let v of [false,true]){
 if(v&&!['experiment','result'].includes(s.id))continue;
 init(v?1080:1920,v?1920:1080);
 draw(s,.64,12,i,data.scenes.length,{words:[{word:'Look at the car ahead.',start:0,end:3}],hookHeadline:data.shorts[s.id==='experiment'?0:1].hook_headline},0);
 let w=v?405:640,h=v?720:360,z=createCanvas(w,h);
 z.getContext('2d').drawImage(canvas,0,0,w,h);
 fs.writeFileSync(path.join(root,'tmp',s.id+(v?'-v':'')+'.png'),z.toBuffer('image/png'))
 }}
}
async function render(name){
 const v=name!=='long',props=JSON.parse(fs.readFileSync(path.join(root,'tmp',name+'-props.json'),'utf8'));
 init(v?1080:1920,v?1920:1080);cache.clear();
 const out=path.join(root,'renders',v?name+'.mp4':'master-16x9.mp4');
 const args=['-nostdin','-v','error','-y','-f','rawvideo','-pixel_format','rgba','-s',W+'x'+H,'-framerate','30','-i','pipe:0','-i',path.join(root,'../../remotion/public',props.audioFile)];
 if(!v)args.push('-i',path.join(root,'audio/sfx_bed.wav'),'-filter_complex','[2:a]volume=-19dB[bed];[1:a][bed]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[a]','-map','0:v','-map','[a]');
 else args.push('-af','loudnorm=I=-14:TP=-1.5:LRA=11');
 args.push('-c:v','libx264','-preset','veryfast','-threads','3','-pix_fmt','yuv420p','-crf','18','-c:a','aac','-ar','48000','-ac','2','-b:a','192k','-movflags','+faststart',out);
 const proc=spawn('ffmpeg',args,{stdio:['pipe','inherit','inherit']});
 const done=once(proc,'close');
 let cursor=0;
 for(let [idx,s] of props.scenes.entries()){
 let dur=s.durationInFrames;
 console.log(name,s.id,dur,'frames',Math.round(cursor/30)+'s');
 for(let j=0;j<dur;j++){
 draw(s,j/(dur-1),j/30,idx,props.scenes.length,props,cursor/30);
 cursor++;
 if(!proc.stdin.write(canvas.data()))await once(proc.stdin,'drain')
 }}
 proc.stdin.end();const [code]=await done;if(code)throw Error('encode failed '+code)
}
async function main(){
 fs.mkdirSync(path.join(root,'tmp'),{recursive:true});
 brandLogo=await loadImage(LOGO_PATH);
 if(process.argv[2]==='render'){for(let n of ['long','short-01','short-02'])await render(n)}
 else {cover(false);cover(true);previews()}
}
main().catch(e=>{console.error(e);process.exit(1)})
