/** Original editable SVG effects. No renderer or dependency is loaded here.
 * t is seconds; the supplied effect study covers [0,4). Load Noto Sans SC first.
 */
const W=1280,H=720,TAU=Math.PI*2;
const clamp=x=>Math.max(0,Math.min(1,x));
const ease=x=>{x=clamp(x);return x*x*(3-2*x);};
const txt=(s,x,y,size,fill,weight=400,extra='')=>`<text x="${x}" y="${y}" font-size="${size}" fill="${fill}" font-weight="${weight}" ${extra}>${s}</text>`;
const svg=body=>`<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}"><style>text{font-family:'Noto Sans SC',sans-serif}</style>${body}</svg>`;
function hole(cx,cy,rx,ry,phase){
 let d='';for(let i=0;i<=120;i++){const a=i/120*TAU;const wobble=1+.028*Math.sin(3*a+phase)+.021*Math.cos(5*a-phase);d+=(i?'L':'M')+(cx+Math.cos(a)*rx*wobble).toFixed(2)+','+(cy+Math.sin(a)*ry*wobble).toFixed(2);}
 return d+'Z';
}
export function paperCanyonSvg(t){
 const phase=t/4*TAU,colors=['#f2ddbb','#e4b58c','#d7906e','#ae755f','#789486','#397a75'];
 let b=`<defs><linearGradient id="sky" x2="0" y2="1"><stop stop-color="#d9ebe2"/><stop offset="1" stop-color="#83b4ae"/></linearGradient><filter id="cut" x="-20%" y="-20%" width="140%" height="140%"><feDropShadow dx="-5" dy="7" stdDeviation="6" flood-color="#402b24" flood-opacity=".18"/></filter><clipPath id="window"><rect x="488" y="90" width="725" height="568" rx="12"/></clipPath></defs><rect width="1280" height="720" fill="#f7f1e6"/>`;
 b+=txt('PAPER / DIMENSION',70,59,16,'#777966',500)+txt('风，把',70,244,66,'#2e534e',600)+txt('纸页吹开。',70,328,66,'#2e534e',600);
 b+=txt('让一张纸，长出空间。',75,417,23,'#74877a')+txt('光影沿着边缘，慢慢向里走。',75,455,18,'#8a9588');
 b+='<path d="M77 511H128" stroke="#a7b4a2" stroke-width="2"/>';
 b+=txt('01  PAPER CANYON',75,651,17,'#496c60',500);
 b+='<g clip-path="url(#window)"><rect x="488" y="90" width="725" height="568" fill="url(#sky)"/><circle cx="917" cy="312" r="51" fill="#f6e9bc"/>';
 for(let i=5;i>=0;i--){
  const dx=Math.sin(phase+i*.1)*(i+1)*6,dy=Math.cos(phase+i*.16)*(i+1)*3;
  const inner=hole(852+dx,363+dy,337-i*43,265-i*34,i*.83);
  b+=`<path d="M478 80H1225V670H478Z ${inner}" fill="${colors[i]}" fill-rule="evenodd" filter="url(#cut)"/><path d="${inner}" fill="none" stroke="#fff9e9" stroke-opacity=".55" stroke-width="1.3"/>`;
  if(i===3){
   const x=850+30*Math.sin(phase),y=359+20*Math.sin(phase-.7);
   b+=`<g transform="translate(${x.toFixed(2)} ${y.toFixed(2)})"><path d="M-37-15C-49-78 49-78 37-15L11 17H-11Z" fill="#faf1d9"/><path d="M-13-15C-24-78 24-78 13-15L5 17H-5Z" fill="#d66d51"/><path d="M-30-40C-22-61 22-61 30-40" fill="none" stroke="#fff9ec" stroke-opacity=".55"/><path d="M-10 17L-7 32M10 17L7 32" stroke="#7a6651" stroke-width="1.4"/><path d="M-9 31H9L6 46H-6Z" fill="#9d7055"/><path d="M-8 34H8" stroke="#d0a782" stroke-width="2"/></g>`;
  }
 }
 b+='</g>'+txt('LAYERED PAPER / 01',1210,694,13,'#919585',400,'text-anchor="end"');
 return svg(b);
}
export function foilTypeSvg(t){
 const reveal=ease(t/1.65),light=-430+t*590;
 let b=`<defs><linearGradient id="foil" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#947757"/><stop offset=".22" stop-color="#e7d7b4"/><stop offset=".43" stop-color="#fff5d6"/><stop offset=".56" stop-color="#b7976d"/><stop offset=".75" stop-color="#e4c995"/><stop offset="1" stop-color="#78613f"/></linearGradient><linearGradient id="beam"><stop stop-color="#fff8df" stop-opacity="0"/><stop offset=".5" stop-color="#fffbea" stop-opacity=".7"/><stop offset="1" stop-color="#fff8df" stop-opacity="0"/></linearGradient><clipPath id="reveal"><rect width="${1280*reveal}" height="720"/></clipPath><clipPath id="letters">${txt('光的形状',640,417,174,'white',700,'text-anchor="middle" letter-spacing="5"')}</clipPath><radialGradient id="halo"><stop stop-color="#4a353e"/><stop offset="1" stop-color="#171821"/></radialGradient></defs><rect width="1280" height="720" fill="#171821"/><ellipse cx="641" cy="322" rx="626" ry="409" fill="url(#halo)"/>`;
 b+=txt('FORM / LIGHT',73,61,17,'#b4a795',500)+txt('TYPE IN MOTION',1207,61,17,'#938d8b',500,'text-anchor="end"');
 b+=txt('光的形状',640,419,174,'none',700,'text-anchor="middle" letter-spacing="5" stroke="#ead8ab" stroke-opacity=".35" stroke-width=".9"');
 b+=`<g clip-path="url(#reveal)">${txt('光的形状',640,420,174,'#070b13',700,'text-anchor="middle" letter-spacing="5"')}${txt('光的形状',640,417,174,'url(#foil)',700,'text-anchor="middle" letter-spacing="5" stroke="#ffeccd" stroke-opacity=".24" stroke-width=".6"')}<g clip-path="url(#letters)"><path d="M${light} 0H${light+150}L${light+430} 720H${light+280}Z" fill="url(#beam)"/></g></g>`;
 b+='<path d="M78 510H1202" stroke="#b6a584" stroke-opacity=".27"/>';
 b+=txt('由轮廓，到光泽。',80,566,27,'#d1c1a5',500)+txt('光让轮廓成为表面。',80,613,18,'#8d8586');
 b+=txt('02 / FOIL STUDY',1201,613,16,'#a79783',500,'text-anchor="end"');
 return svg(b);
}

// Canvas counterparts preserve local font registration and paper shadows in
// offline renderers whose SVG image decoder does not draw text or SVG filters.
function label(c,s,x,y,size,color,weight=400,align='left'){
 c.font=`${weight} ${size}px "Noto Sans SC"`;c.fillStyle=color;c.textAlign=align;c.textBaseline='alphabetic';c.fillText(s,x,y);
}
export function drawPaperCanyon(c,t,{Path2D:PathCtor}){
 const phase=t/4*TAU,colors=['#f2ddbb','#e4b58c','#d7906e','#ae755f','#789486','#397a75'];
 c.clearRect(0,0,W,H);c.fillStyle='#f7f1e6';c.fillRect(0,0,W,H);
 label(c,'PAPER / DIMENSION',70,59,16,'#777966',500);label(c,'风，把',70,244,66,'#2e534e',600);label(c,'纸页吹开。',70,328,66,'#2e534e',600);
 label(c,'让一张纸，长出空间。',75,417,23,'#74877a');label(c,'光影沿着边缘，慢慢向里走。',75,455,18,'#8a9588');
 c.strokeStyle='#a7b4a2';c.lineWidth=2;c.beginPath();c.moveTo(77,511);c.lineTo(128,511);c.stroke();label(c,'01  PAPER CANYON',75,651,17,'#496c60',500);
 c.save();c.beginPath();c.roundRect(488,90,725,568,12);c.clip();const sky=c.createLinearGradient(0,90,0,658);sky.addColorStop(0,'#d9ebe2');sky.addColorStop(1,'#83b4ae');c.fillStyle=sky;c.fillRect(488,90,725,568);c.fillStyle='#f6e9bc';c.beginPath();c.arc(917,312,51,0,TAU);c.fill();
 for(let i=5;i>=0;i--){const dx=Math.sin(phase+i*.1)*(i+1)*6,dy=Math.cos(phase+i*.16)*(i+1)*3;const inner=hole(852+dx,363+dy,337-i*43,265-i*34,i*.83);c.save();c.shadowColor='#402b2440';c.shadowOffsetX=-5;c.shadowOffsetY=8;c.shadowBlur=12;c.fillStyle=colors[i];c.fill(new PathCtor('M478 80H1225V670H478Z '+inner),'evenodd');c.restore();c.save();c.clip(new PathCtor(inner));for(const [w,a] of [[24,'14'],[14,'18'],[6,'25']]){c.strokeStyle='#543222'+a;c.lineWidth=w;c.stroke(new PathCtor(inner));}c.restore();c.strokeStyle='#fff9e980';c.lineWidth=1.3;c.stroke(new PathCtor(inner));
  if(i===3){const x=850+30*Math.sin(phase),y=359+20*Math.sin(phase-.7);c.save();c.translate(x,y);for(const [p,color] of [['M-37-15C-49-78 49-78 37-15L11 17H-11Z','#faf1d9'],['M-13-15C-24-78 24-78 13-15L5 17H-5Z','#d66d51'],['M-9 31H9L6 46H-6Z','#9d7055']]){c.fillStyle=color;c.fill(new PathCtor(p));}c.strokeStyle='#7a6651';c.lineWidth=1.4;c.stroke(new PathCtor('M-10 17L-7 32M10 17L7 32'));c.restore();}
 }
 c.restore();label(c,'LAYERED PAPER / 01',1210,694,13,'#919585',400,'right');
}
const foilLayers = new WeakMap();
export function drawFoilType(c,t,{createCanvas}){
 const reveal=ease(t/1.65),light=-430+t*590;
 c.clearRect(0,0,W,H);const bg=c.createRadialGradient(641,322,10,641,322,710);bg.addColorStop(0,'#4a353e');bg.addColorStop(1,'#171821');c.fillStyle=bg;c.fillRect(0,0,W,H);
 label(c,'FORM / LIGHT',73,61,17,'#b4a795',500);label(c,'TYPE IN MOTION',1207,61,17,'#938d8b',500,'right');
 c.font='700 174px "Noto Sans SC"';c.textAlign='center';c.textBaseline='alphabetic';c.lineWidth=.9;c.strokeStyle='#ead8ab75';c.strokeText('光的形状',640,419);
 c.save();c.beginPath();c.rect(0,0,1280*reveal,720);c.clip();c.fillStyle='#070b13';c.fillText('光的形状',640,420);
 let layer=foilLayers.get(c);if(!layer){layer=createCanvas(1280,720);foilLayers.set(c,layer);}const l=layer.getContext('2d');l.globalCompositeOperation='source-over';l.clearRect(0,0,1280,720);const foil=l.createLinearGradient(280,230,1010,475);for(const [offset,color] of [[0,'#947757'],[.22,'#e7d7b4'],[.43,'#fff5d6'],[.56,'#b7976d'],[.75,'#e4c995'],[1,'#78613f']])foil.addColorStop(offset,color);
 l.font='700 174px "Noto Sans SC"';l.textAlign='center';l.textBaseline='alphabetic';l.fillStyle=foil;l.fillText('光的形状',640,417);
 l.globalCompositeOperation='source-atop';for(let y=229;y<440;y+=2){l.fillStyle=y%4?'#fff8d514':'#21171313';l.fillRect(190,y,900,.6);}const beam=l.createLinearGradient(light,0,light+440,0);beam.addColorStop(0,'#fff8df00');beam.addColorStop(.5,'#fffbeaaf');beam.addColorStop(1,'#fff8df00');l.fillStyle=beam;l.beginPath();l.moveTo(light,0);l.lineTo(light+150,0);l.lineTo(light+430,720);l.lineTo(light+280,720);l.closePath();l.fill();c.drawImage(layer,0,0);c.restore();
 c.strokeStyle='#b6a58445';c.lineWidth=1;c.beginPath();c.moveTo(78,510);c.lineTo(1202,510);c.stroke();label(c,'由轮廓，到光泽。',80,566,27,'#d1c1a5',500);label(c,'光让轮廓成为表面。',80,613,18,'#8d8586');label(c,'02 / FOIL STUDY',1201,613,16,'#a79783',500,'right');
}
