// US data investigations. All positions and values come from the source table.
const {createCanvas,loadImage}=require('../episodes/003-phantom-traffic/node_modules/@napi-rs/canvas');
const fs=require('fs'),{spawn}=require('child_process'),{once}=require('events');
const ep=fs.readFileSync('current.txt','utf8').trim(),board=JSON.parse(fs.readFileSync(ep+'/storyboard.json'));
const {rows,labels}=board.facts, {words,edges}=JSON.parse(fs.readFileSync(ep+'/cuts.json'));
const brand=require('../brand/deltaproof-brand-tokens.json').colors;
const fg='#F2F6FF',muted='#A9BBD7',bg='#071329',line='#293F60',colors=[brand.accent_mint||'#47F5CC','#FFB65B'];
const clamp=v=>Math.max(0,Math.min(1,v)),ease=v=>clamp(v)**2*(3-2*clamp(v));
let g,canvas,W,H,V,logo;
function setup(w,h){
 W=w;H=h;V=h>w;canvas=createCanvas(w,h);g=canvas.getContext('2d');
 g.textBaseline='middle';g.lineCap='round';g.lineJoin='round';
}
function text(t,x,y,size,c=fg,max=W-160,align='left',bold=true){
 g.font=(bold?'bold ':'')+size+'px "DejaVu Sans", Arial';g.fillStyle=c;g.textAlign=align;
 g.fillText(String(t),x,y,max);
}
function dot(x,y,r,c){g.fillStyle=c;g.beginPath();g.arc(x,y,Math.max(0,r),0,Math.PI*2);g.fill()}
function stroke(x,y,u,v,c,w=2){g.strokeStyle=c;g.lineWidth=w;g.beginPath();g.moveTo(x,y);g.lineTo(u,v);g.stroke()}
function num(n){return Number(n.toFixed(2)).toLocaleString('en-US',{maximumFractionDigits:2})}
function base(t){
 const grad=g.createRadialGradient(W*(.68+.13*Math.sin(t/7)),H*.44,0,W*.65,H*.5,W*.78);
 grad.addColorStop(0,'#133966');grad.addColorStop(1,bg);g.fillStyle=grad;g.fillRect(0,0,W,H);
 for(let j=0;j<100;j++)dot((j*457+t*5)%W,(j*171)%H,1.5,'#FFFFFF22');
}
function lights(focus,t,x,y,w,h){
 const r=rows[focus], count0=Math.round(10*r[1]),count1=Math.round(10*r[2]);
 const dx=w/49,dy=h/19,rad=Math.min(dx,dy)*.38;
 for(let i=0;i<1000;i++){
   const j=i<count0?i:999-i;
   const active=i<count0||j<count1;
   const hue=i<count0?colors[0]:colors[1];
   const e=ease((t-j*.004)*2);
   dot(x+(i%50)*dx,y+Math.floor(i/50)*dy,rad,active&&e>.3?hue:'#3E5271');
 }
 text('1,000 lights   /   '+count0+' coal   +   '+count1+' gas   +   '+(1000-count0-count1)+' other',x,y+h+42,26,fg,w);
}
function chart(kind,focus,t,x,y,w,h,cover=false){
 if(board.episode_slug==="004-data-lab"&&!cover&&["dots","bars"].includes(kind)){
   lights(focus,t,x,y,w,h);return;
 }
 const max=Math.max(...rows.flatMap(r=>r.slice(1))),r=rows[focus];
 const X=i=>x+w*(rows[i][0]-rows[0][0])/(rows.at(-1)[0]-rows[0][0]);
 const Y=v=>y+h*(1-v/max);
 const p=cover?1:ease(t/1.35);
 if(kind==='lines'||kind==='gap'){
   const gap=kind==='gap',delta=a=>a[1]-a[2],lim=Math.max(...rows.map(a=>Math.abs(delta(a))))||1;
   const get=(a,k)=>gap?y+h*(.5-.48*delta(a)/lim):Y(a[k+1]);
   for(let i=0;i<5;i++){
     const z=y+i*h/4;
     stroke(x,z,x+w,z,gap&&i===2?fg:line,gap&&i===2?3:1.7);
     if(!cover&&!gap)text(num(max*(1-i/4)),x-16,z,22,muted,93,'right');
   }
   for(let k=0;k<(gap?1:2);k++){
     for(let i=1;i<rows.length;i++){
       const q=clamp(p*(rows.length-1)-(i-1));
       if(!q)break;
       const a=get(rows[i-1],k),b=get(rows[i],k),c=gap?colors[+(delta(rows[i])<0)]:colors[k];
       stroke(X(i-1),a,X(i-1)+(X(i)-X(i-1))*q,a+(b-a)*q,c,cover?16:7);
     }
   }
   const marker=X(focus);
   stroke(marker,y-12,marker,y+h,fg+'66',2);
   for(let k=0;k<(gap?1:2);k++){
     const z=get(r,k);
     dot(marker,z,21+5*Math.sin(t*3),colors[k]+'44');dot(marker,z,13,fg);dot(marker,z,8,colors[k]);
   }
   if(!cover){
     for(let i of [0,rows.length-1])text(rows[i][0],X(i),y+h+30,25,muted,120,i?'right':'left');
     if(gap)text(labels[0]+' minus '+labels[1]+'   '+num(delta(r)),x,y-30,29,fg,w);
   }
 }else{
   for(let k=0;k<2;k++){
     const cy=y+h*(.23+k*.54),v=r[k+1]/max;
     if(kind==='bars'){
       stroke(x,cy,x+w,cy,line,h*.2);
       if(v>0)stroke(x,cy,x+w*v*p,cy,colors[k],h*.2);
     }else{
       for(let i=0;i<100;i++){
         const on=i<Math.round(v*100);
         dot(x+(i%20)*w/19,cy+(Math.floor(i/20)-2)*h*.078,Math.min(w/48,h*.031)*(on?ease((t-i*.009)*2):1),on?colors[k]:line);
       }
     }
   }
   text('Scale   0 – '+num(max)+'   /   highest observation',x,y+h+25,24,muted,w);
 }
}
function frame(t,i,cap){
 base(t);
 const sc=board.scenes[i],u=t-edges[i],span=edges[i+1]-edges[i],focus=rows.findIndex(r=>r[0]===sc.year);
 const part=Math.floor(u/6),kind=part%2?['lines','bars','gap','dots'][(i+part)%4]:sc.view;
 const x=V?72:105,top=V?208:62;
 g.drawImage(logo,x,top-30,60,60);text('DeltaProof',x+75,top,32,fg,270);
 text('US   /   '+String(i+1).padStart(2,'0')+'    '+('━'.repeat(2))+'    10',W-x,top,26,muted,340,'right');
 text(sc.heading,x,(V?340:175)+18*(1-ease(u*2)),V?62:72,fg,W-2*x);
 text(board.unit+'   •   '+rows[0][0]+' – '+rows.at(-1)[0],x,V?417:251,32,muted,W-2*x);
 text(sc.year,x,V?531:389,V?104:112,fg,500);
 for(let k=0;k<2;k++){
   const px=V?x+k*448:x,py=V?650:510+k*181;
   dot(px+10,py,9,colors[k]);text(labels[k],px+33,py,32,fg,V?370:460);
   text(num(rows[focus][k+1]),px,py+77,V?66:72,colors[k],V?390:470);
 }
 chart(board.episode_slug==='004-data-lab'&&i===0&&part%2===0?'dots':kind,focus,u%6,V?123:735,V?850:349,V?810:1035,V?398:405);
 text('WORLD BANK    /    WORLD DEVELOPMENT INDICATORS',x,V?1360:862,21,muted,W-2*x);
 if(cap)text(cap,W/2,V?1485:966,V?48:42,fg,V?839:1660,'center');
 stroke(x,H-49,W-x,H-49,line,5);stroke(x,H-49,x+(W-2*x)*(V?u/span:t/edges.at(-1)),H-49,colors[0],5);
}
async function movie(index,start,end,name){
 setup(index<0?1920:1080,index<0?1080:1920);
 const duration=end-start,fps=20,rate=index<0?1:Math.max(.9,Math.min(1.12,duration/42));
 if(index>=0&&(duration/rate<30.1||duration/rate>55.7))throw Error('Short duration');
 const proc=spawn('ffmpeg',['-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgba','-s',W+'x'+H,'-r',String(fps),'-i','pipe:0','-ss',String(start),'-t',String(duration),'-i',ep+'/audio/narration.wav','-af','atempo='+rate+',loudnorm=I=-16:TP=-1.5:LRA=9','-ar','48000','-c:a','aac','-b:a','160k','-c:v','libx264','-threads','3','-preset','veryfast','-crf','17','-pix_fmt','yuv420p','-movflags','+faststart','-shortest',ep+'/renders/'+name+'.mp4'],{stdio:['pipe','ignore','inherit']});
 const done=once(proc,'close');let wi=0;
 for(let n=0;n<Math.ceil(duration*fps/rate);n++){
   const t=start+n*rate/fps;
   while(wi+1<words.length&&words[wi+1].start<=t)wi++;
   const size=V?4:8;
   let i=index<0?Math.max(0,edges.findLastIndex(e=>e<=t)):index;
   const j=Math.floor(wi/size)*size;
   const cap=words.slice(j,j+size).filter(w=>w.start>=start-.01&&w.start<end).map(w=>w.word).join(' ');
   frame(t,Math.min(i,9),cap);
   if(!proc.stdin.write(canvas.data()))await once(proc.stdin,'drain');
 }
 proc.stdin.end();if((await done)[0])throw Error('encode');
}
(async()=>{
 logo=await loadImage('brand/deltaproof-logo-800x800.png');
 setup(1280,720);base(0);
 g.drawImage(logo,66,55,82,82);text('DeltaProof',161,97,40);
 const title=board.thumbnail_text.toUpperCase().split(' '),split=Math.ceil(title.length/2);
 text(title.slice(0,split).join(' '),65,283,115,fg,640);
 text(title.slice(split).join(' '),65,419,116,colors[0],640);
 chart('lines',rows.findIndex(a=>a[0]===board.scenes[0].year),3,758,170,450,377,true);
 text(labels.join('   /   '),70,612,40,fg,1080);
 fs.writeFileSync(ep+'/renders/thumbnail.png',canvas.toBuffer('image/png'));
 if(process.argv.includes('--preview')){setup(1920,1080);frame(4,0,'DeltaProof');fs.writeFileSync(ep+'/renders/sample.jpg',canvas.toBuffer('image/jpeg'));return}
 await movie(-1,0,edges.at(-1),'master-16x9');
 await movie(0,edges[0],edges[1],'short-01');
 await movie(5,edges[5],edges[6],'short-02');
})().catch(()=>process.exit(1));
