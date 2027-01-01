"use strict";
const $ = id => document.getElementById(id);
const cuts=['Caption','Body','Subhead','Display'], styles=['Regular','Italic','Bold','Bold Italic'];
const fmt = n => Number(n).toLocaleString('en-US');
const uniq = a => Array.from(new Set(a));
const clean = s => String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const datum = s => typeof s==='object' ? JSON.stringify(s) : String(s??'');
const id = (i,p) => i+'-'+p;
const label = f => [f.family,f.cut,f.style].join(' · ');
const changed = r => r.change!=='unchanged';
const fromClick=(a,b)=>Array.from(a.querySelectorAll(b));
const byLogical=new Map(), byId=new Map(), faces=new Map(), byPart=new Map(), bySource=new Map(), reverse=new Map(), dependents=new Map();
const bucket = (map,k,x) => {if(!map.has(k))map.set(k,[]);map.get(k).push(x)};
let D, pages, current='', selection=[], chosen=[], matching, states={}, historyStack=[], conflicts, conflictRows, timer, storeKey;
let focus, key='', keyTimer, camera, activeFamily='Text', importQueue=[], selectedPin, hover, activeDetail;
const read=r=>states[r.i]||{};
const checked=r=>read(r).checked===true;
const known=r=>!!read(r).reviewed;
const edit=r=>states[r.i]??=(Object.create(null));
const comment=r=>read(r).comment??'';
function tell(message) {
 $('notice').textContent=message;$('notice').hidden=false;
 clearTimeout(timer);timer=setTimeout(()=>$('notice').hidden=true,4200)
}
function save(){
 try{
  const records=[];
  for(const i in states){
   const row=D.rows[i],s=states[i];
   if(!row||!(s.reviewed||s.comment||s.pin||s.occurrence))continue;
   // Compact status bits, with variable-length notes only when present.
   const item=[row.id,s.reviewed?(checked(row)?1:2):0];
   if(s.comment||s.pin||s.occurrence)item.push(s.comment||'');
   if(s.pin||s.occurrence)item.push(s.pin||null);
   if(s.occurrence)item.push(s.occurrence);
   records.push(item)
  }
  localStorage.setItem(storeKey,JSON.stringify({records,importQueue}));$('saving').textContent='Saved locally';$('saving').className=''}
 catch{$('saving').textContent='Unsaved · export CSV';$('saving').className='bad'}
}
function initialize(){
 D.faces.forEach(f=>{faces.set(f.id,f);$('face').add(new Option(label(f),f.id))});
 D.rows.forEach((r,i)=>{
  r.i=i;r.f=faces.get(r.face);r.a??=r.b;
  byId.set(r.id,r);bucket(byLogical,r.logical,r);
  for(let j=0;j<r.parts.length;j++){
   const p=r.parts[j];bucket(byPart,p.part,[r,j]);if(p.source)bucket(bySource,p.source,[r,j]);
   if(p.of&&(!p.path||p.path.endsWith('Z')))bucket(reverse,p.of,[r,j]);
   for(const parent of p.users||[])bucket(dependents,parent,p.source);
  }
  for(const other of r.uses)if(!r.parts.some(p=>p.of===other&&(!p.path||p.path.endsWith('Z'))))bucket(reverse,other,[r,-1]);
  let words=[r.logical,r.name,r.id,r.unicode,label(r.f),r.findings.join(' ')];
  for(let p of r.parts)words.push(p.role,p.part,p.id,p.source,p.of);
  for(const obj of r.similar)if(obj.reason)words.push(obj.reason);
  r.search=words.join(' ').toLowerCase()
 });
 pages=[...byLogical.keys()];
 storeKey=['Intreccio-v2',D.revision,D.before,D.after].join('/');
 try{
  let d=JSON.parse(localStorage.getItem(storeKey)||'{}');
  for(const [id,flag,comment,pin,occurrence] of d.records||[]){
    const row=byId.get(id);if(row)states[row.i]={reviewed:flag>0,checked:flag===1,comment,pin,occurrence}
  }
  importQueue=d.importQueue||[];
 }catch{}
 save();
 if(innerWidth<1100)$('workspace').classList.add('hide');
 if(importQueue.length)tell(fmt(importQueue.length)+' comments await reconciliation in Guide.');
 current=D.rows.find(changed)?.logical??(byLogical.has('A')?'A':pages[0]);resetCamera();recount();filter(false);page();
 $('main').focus({preventScroll:true})
}
function recount(){
 let count=0, flagged=0;
 conflicts=new Map();conflictRows=new Set();
 for(const k in states){
  const r=D.rows[k];if(!r||!known(r))continue;
  count++;if(checked(r))flagged++;
  for(let p of r.parts)if(p.source&&bySource.get(p.source).length>1){
   if(!conflicts.has(p.source))conflicts.set(p.source,[new Set(),new Set()]);
   conflicts.get(p.source)[checked(r)?1:0].add(r)
  }
 }
 for(const [s,[keep,redo]] of conflicts){
  if(!keep.size||!redo.size)conflicts.delete(s);
  else [...keep,...redo].forEach(r=>conflictRows.add(r))
 }
 $('conflicts').hidden=!conflicts.size;$('conflicts').textContent=fmt(conflicts.size)+' conflicts';
 $('totals').textContent=fmt(count)+' / '+fmt(D.rows.length)+' reviewed';
 $('totals').title=fmt(flagged)+' explicitly marked for refinement';
 $('progress').max=D.rows.length;$('progress').value=count
}
function filtering(){
 const q=$('query').value.trim(), c=$('change').value,t=$('status').value,f=$('face').value;
 const literal=q.startsWith('='),raw=literal?q.slice(1):q;
 const terms=raw.toLowerCase().split(/\s+/);
 const unicode=[...raw].length===1?'u+'+raw.codePointAt(0).toString(16).padStart(4,'0'):'';
 return r=>{
  if(c==='changed'&&!changed(r)||c==='unchanged'&&changed(r))return false;
  if((c==='outline'||c==='anchors')&&!r.change.includes(c))return false;
  if(f&&!(f===r.face||f==='@'+r.f.family))return false;
  if(t==='reviewed'&&!known(r)||t==='unreviewed'&&known(r)||t==='flagged'&&!(known(r)&&checked(r))||
     t==='retained'&&!(known(r)&&!checked(r))||t==='commented'&&!comment(r)||t==='findings'&&!r.findings.length||
     t==='conflict'&&!conflictRows.has(r))return false;
  if(!q)return true;
  if(!literal&&/^U\+[\dA-F]{4,6}$/i.test(q))return r.unicode.split(' ').includes(q.toUpperCase());
  if(literal)return [r.logical,r.name,r.id,r.unicode].includes(raw);
  return unicode&&r.search.includes(unicode)||terms.every(term=>r.search.includes(term))
 }
}
function filter(navigate=true){
 const q=$('query').value.trim();
 selection=D.rows.filter(filtering());matching=new Set(selection);chosen=uniq(selection.map(r=>r.logical));
 const char=[...q].length===1?'U+'+q.codePointAt(0).toString(16).toUpperCase().padStart(4,'0'):q.toUpperCase();
 const hit=chosen.find(l=>l===q||'='+l===q)||selection.find(r=>r.unicode&&r.unicode.split(' ').includes(char))?.logical;
 if(hit)chosen=[hit,...chosen.filter(l=>l!==hit)];
 $('selection').textContent=fmt(chosen.length)+' glyphs · '+fmt(selection.length)+' instances';
 $('bulk').textContent='Confirm '+fmt(selection.length)+' matching';$('bulk').disabled=!selection.length;
 if(navigate&&chosen.length&&(hit||!chosen.includes(current))){go(hit||chosen[0]);return}
 if(navigate&&chosen.length&&hit!==current)page(true);
 sync();
}
function sync(scroll=true){
 const pos=chosen.indexOf(current);
 $('changedOnly').setAttribute('aria-pressed',$('change').value==='changed');
 $('position').textContent=pos<0?'Outside selection':fmt(pos+1)+' / '+fmt(chosen.length);
 $('prev').disabled=$('next').disabled=!chosen.length;
 $('back').disabled=!historyStack.length;
 const rows=byLogical.get(current);
 $('pageCount').textContent=rows.filter(changed).length+' changed · '+rows.filter(known).length+' / '+rows.length+' reviewed';
 if(scroll&&pos>=0){
  const l=$('list');l.replaceChildren(virtualHeight(chosen.length));
  if(pos*37<l.scrollTop||(pos+1)*37>l.scrollTop+l.clientHeight)l.scrollTop=Math.max(0,pos*37-l.clientHeight/2)
 }
 drawList()
}
function virtualHeight(n){let div=document.createElement('div');div.style.height=n*37+'px';return div}
function drawList(){
 const el=$('list'),a=Math.max(0,Math.floor(el.scrollTop/37)-5),b=Math.min(chosen.length,a+Math.ceil(el.clientHeight/37)+12);
 const list=virtualHeight(chosen.length);
 if(!chosen.length)list.textContent='No matches. The current page remains open.';
 for(let j=a;j<b;j++){
  const name=chosen[j],rows=byLogical.get(name),btn=document.createElement('button');
  btn.style.cssText='position:absolute;top:'+j*37+'px';
  btn.className='item'+(name===current?' current':'');
  btn.innerHTML='<span>'+clean(name)+'</span><b>'+(rows.some(r=>comment(r))?'✎ ':'')+
   (rows.some(r=>known(r)&&checked(r))?'⚑ ':'')+(rows.every(known)?'✓ ':'')+(rows.some(changed)?'●':'')+'</b>';
  btn.title=name;btn.onclick=()=>{go(name);if(innerWidth<800)$('workspace').classList.add('hide')};list.append(btn)
 }
 el.replaceChildren(list)
}
function snapshot(){return {current,filters:['query','change','status','face'].map(i=>$(i).value),focus,camera:{...camera},top:$('main').scrollTop,left:$('main').scrollLeft,index:$('list').scrollTop}}
function go(name,i=-1,j=-1,linked=false){
 if(!byLogical.has(name))return;
 if(linked)historyStack.push(snapshot());
 dismiss();current=name;focus=i<0?null:{i,j};resetCamera();page();
 if(i>=0)requestAnimationFrame(()=>$('cell'+i)?.scrollIntoView({block:'center',inline:'nearest'}));
 if(j>=0)detail(i,j)
}
function back(){
 const snap=historyStack.pop();if(!snap)return;
 dismiss();current=snap.current;focus=snap.focus;camera=snap.camera;
 ['query','change','status','face'].forEach((id,i)=>$(id).value=snap.filters[i]);
 filter(false);page();$('main').scrollTo(snap.left,snap.top);$('list').scrollTop=snap.index;
}
function step(d){
 if(!chosen.length)return;
 let pos=chosen.indexOf(current);
 if(pos<0)pos=d>0?-1:0;
 go(chosen[(pos+d+chosen.length)%chosen.length])
}
function status(r){
 return (known(r)?(checked(r)?'Refine':'Retain'):'Pending')+(read(r).pin?' · pin':'')+(conflictRows.has(r)?' · conflict':'')
}
function refresh(filters=true){
 save();recount();
 if(filters)filter(false);else sync(false);
 document.querySelectorAll('[data-state]').forEach(x=>{
  let r=D.rows[x.dataset.state];x.textContent=status(r);x.className=known(r)?'key':'state';
  const cb=x.closest('.cell').querySelector('input[type=checkbox]');cb.checked=checked(r)
 })
}
function decide(r,value){
 Object.assign(edit(r),{checked:value,reviewed:true});refresh()
}
function confirmRows(rows){
 for(let r of rows)Object.assign(edit(r),{checked:checked(r),reviewed:true});
 refresh();tell('Confirmed '+fmt(rows.length)+' instance choices.')
}
function markComment(el){
 let r=D.rows[el.dataset.comment];edit(r).comment=el.value;
 document.querySelectorAll('textarea[data-comment="'+r.i+'"]').forEach(x=>{if(x!==el)x.value=el.value});
 save();if($('status').value==='commented')filter(false);else drawList()
}
// Geometry and coordinates are in em units except at the drawing boundary.
function landmark(path){
 const m=/^M\s*(-?[\d.]+)[,\s]+(-?[\d.]+)\s*$/i.exec(path||'');
 return m?[+m[1],+m[2]]:null
}
function bbox(path,upm=1) {
 const dot=landmark(path);if(dot)return [...dot,...dot].map(x=>x/upm);
 if(!path)return [0,0,0,0];
 const m=$('measure');m.setAttribute('d',path);let b=m.getBBox();
 return [b.x/upm,b.y/upm,(b.x+b.width)/upm,(b.y+b.height)/upm]
}
function bounds(r){
 if(!r.box){
  const upm=r.f.upm;
  r.old=bbox(r.b,upm);r.now=bbox(r.a,upm);
  r.box=union([r.old,r.now,[0,0,Math.max(r.bw,r.aw)/upm,0]]);
  r.delta=[r.now[0]-r.old[0],r.now[1]-r.old[1]]
 }
 return r.box
}
function union(boxes){return [0,1,2,3].map(i=>Math[i<2?'min':'max'](...boxes.map(b=>b[i])))}
function view(rows){
 let [x,y,X,Y]=union(rows.map(bounds));return {x:(x+X)/2,y:(y+Y)/2,w:Math.max(.25,X-x),h:Math.max(.32,Y-y)}
}
let pageView;
function resetCamera(){camera={x:0,y:0,z:1}}
function fit(){if(activeDetail)activeDetail.spot=null;resetCamera();redraw()}
function zoom(f,x=0,y=0){
 const z=Math.max(.4,Math.min(250,camera.z*f));
 camera.x+=(1-camera.z/z)*x;camera.y+=(1-camera.z/z)*y;camera.z=z;redraw()
}
function drawing(r,which,occ=-1,thumb=false) {
 let label=which==='b'?'Before':which==='a'?'After':'Overlay';
 return '<figure><canvas aria-label="'+clean(r.id+' '+label)+'" tabindex="'+(thumb?-1:0)+'" data-i="'+r.i+'" data-path="'+which+'" data-occ="'+occ+'" data-thumb="'+(thumb?'1':'0')+'"></canvas><figcaption>'+label+'</figcaption></figure>'
}
function trio(r,occ,thumb=false,expanded=false){
 return '<div class="trio">'+['b','a','o'].map(k=>drawing(r,k,occ,thumb)).join('')+
  (expanded&&changed(r)?locationPanel(r):'')+'</div>'
}
function offset(r){
 bounds(r);return $('alignment').value==='landmark'?r.delta:[0,0]
}
function alignNote(r){
 let d=offset(r);
 return $('alignment').value==='native'?'Native origin':'Before shift ('+d.map(v=>(v*r.f.upm).toFixed(1)).join(', ')+') units'
}
// The two source panels always use the untouched paths. Only the third panel
// offers a contrast-enhanced mask. Compare both layers on one pixel grid to
// cancel shared anti-aliasing, including at counters and overlaps.
const red='#db4500',blue='#006ae0';
const buffer=document.createElement('canvas'),mask=buffer.getContext('2d',{willReadFrequently:true});
function coverage(path,w,h,matrix){
 if(buffer.width!==w||buffer.height!==h){buffer.width=w;buffer.height=h}
 else {mask.resetTransform();mask.clearRect(0,0,w,h)}
 mask.setTransform(...matrix);
 if(path)mask.fill(new Path2D(path));
 return mask.getImageData(0,0,w,h)
}
function compareMask(c,r,boost,dx,dy){
 const {a,d,e,f}=c.getTransform(),{width:w,height:h}=c.canvas;
 const before=coverage(r.b,w,h,[a,0,0,d,e+dx*r.f.upm*a,f+dy*r.f.upm*d]).data;
 const after=coverage(r.a,w,h,[a,0,0,d,e,f]).data;
 const out=mask.createImageData(w,h),ink=out.data;
 // A one-CSS-pixel halo emphasizes minute edits at grid scale. Never
 // spread colour over a pixel that actually has the opposite sign.
 const radius=boost?Math.round(w/c.canvas.clientWidth):0;
 for(let i=3;i<after.length;i+=4){
  const diff=after[i]-before[i],abs=Math.abs(diff);
  if(abs===0||!radius)continue;
  const x=(i>>2)%w,y=Math.floor((i>>2)/w);
  const glow=Math.min(186,abs*5);
  for(let iy=Math.max(-radius,-y);iy<=Math.min(radius,h-y-1);iy++)
   for(let ix=Math.max(-radius,-x);ix<=Math.min(radius,w-x-1);ix++){
    if(ix*ix+iy*iy>radius*radius)continue;
    const k=i+4*(iy*w+ix);
    if(ink[k]>=glow||after[k]!==before[k])continue;
    ink[k-3]=diff>0?0:219;ink[k-2]=diff>0?106:69;ink[k-1]=diff>0?224:0;ink[k]=glow
   }
 }
 const gray=boost?[183,194,190]:[27,47,45];
 for(let i=3;i<after.length;i+=4){
  const diff=after[i]-before[i];
  const shared=Math.min(after[i],before[i]);
  if(!diff&&ink[i])continue;
  const delta=Math.min(255,Math.abs(diff)*(boost?8:1));
  const alpha=Math.min(255,shared+delta);
  if(!alpha)continue;
  const t=delta/alpha;
  ink[i-3]=gray[0]*(1-t)+(diff>0?0:219)*t;
  ink[i-2]=gray[1]*(1-t)+(diff>0?106:69)*t;
  ink[i-1]=gray[2]*(1-t)+(diff>0?224:0)*t;ink[i]=alpha
 }
 mask.putImageData(out,0,0);
 c.save();c.resetTransform();c.drawImage(buffer,0,0);c.restore()
}
let flipping=false;
function flip(on){
 if(on===flipping)return;
 flipping=on;document.body.classList.toggle('flipping',on);
 for(let el of document.querySelectorAll('canvas[data-path="a"][data-thumb="0"]'))if(el.visible)draw(el)
}
document.addEventListener('pointerdown',e=>{
 const button=e.target.closest('[data-flip]');
 if(button){button.setPointerCapture(e.pointerId);flip(true)}
});
for(const name of ['pointerup','pointercancel','lostpointercapture'])
 document.addEventListener(name,e=>{if(e.target.closest('[data-flip]'))flip(false)});
document.addEventListener('keyup',e=>{if(e.key.toUpperCase()==='F'||e.key===' '||e.key==='Enter')flip(false)});
window.addEventListener('blur',()=>flip(false));
function draw(el){
 if($('modal').open&&!el.closest('#modal'))return;
 const r=D.rows[el.dataset.i],u=r.f.upm,thumb=el.dataset.thumb==='1';
 const map=el.hasAttribute('data-overview');
 const v=thumb?view([r]):pageView,cam=thumb?{x:0,y:0,z:1}:camera;
 if(map){
  const [x,y,x1,y1]=union([r.old,r.now,...regions(r).map(q=>q.box)]);
  Object.assign(v,{x:(x+x1)/2,y:(y+y1)/2,w:Math.max(x1-x,.1),h:Math.max(y1-y,.1)})
 }
 const w=el.clientWidth,h=el.clientHeight,ratio=Math.max(2,window.devicePixelRatio||1);
 if(!w||!h)return;
 const [dx,dy]=thumb?[0,0]:offset(r),overlay=el.dataset.path==='o',
       swapped=!thumb&&flipping&&el.dataset.path==='a',
       mode=overlay?(thumb?'boost':$('mode').value):swapped?'b':el.dataset.path;
 // Resize and intersection observations may both fire on one frame.
 const signature=[w,h,ratio,cam.x,cam.y,cam.z,dx,dy,mode,el.dataset.occ,read(r).pin,map?activeDetail?.spot:null].join('/');
 if(signature===el.lastPaint)return;
 el.lastPaint=signature;
 el.width=Math.round(w*ratio);el.height=Math.round(h*ratio);
 const c=el.getContext('2d'),s=.82*Math.min(w/v.w,h/v.h)*cam.z;
 const X=w/2-(v.x+cam.x)*s,Y=h/2+(v.y+cam.y)*s;
 el.view={s,X,Y,u};
 c.scale(ratio,ratio);c.fillStyle='#fdfdfb';c.fillRect(0,0,w,h);
 if(!map)el.nextElementSibling.textContent=swapped?'Before · flip':overlay?
  ({boost:'Highlight',diff:'Exact overlay',outline:'Outlines',b:'Before only',a:'After only'})[mode]:mode==='a'?'After':'Before';
 if(!thumb){
  c.strokeStyle='#c7d4d2';c.lineWidth=.75;c.beginPath();
  c.moveTo(0,Y);c.lineTo(w,Y);c.moveTo(X,0);c.lineTo(X,h);c.stroke();
  c.setLineDash([2.5,3]);
  for(let k of (mode==='a'?['a']:mode==='b'?['b']:['a','b'])){
   const adv=X+s*(k==='a'?r.aw:r.bw)/u;
   c.strokeStyle=r.aw===r.bw?'#aac1bf':k==='a'?blue:red;
   c.beginPath();c.moveTo(adv,0);c.lineTo(adv,h);c.stroke()
  }
  c.setLineDash([])
 }
 c.translate(X,Y);c.scale(s/u,-s/u);
 function paint(path,color,shift,outline=false){
  if(!path)return;c.save();if(shift)c.translate(dx*u,dy*u);
  const shape=new Path2D(path);
  if(outline){c.lineWidth=1.35*u/s;c.strokeStyle=color;c.stroke(shape)}
  else{c.fillStyle=color;c.fill(shape)}
  c.restore()
 }
 if(mode==='a'||mode==='b')paint(r[mode],'#172322',mode==='b');
 else if(mode==='outline'){
  c.globalCompositeOperation='multiply';
  paint(r.b,red,true,true);paint(r.a,blue,false,true);
  c.globalCompositeOperation='source-over'
 }else if(r.a===r.b)paint(r.a,mode==='boost'?'#b7c2be':'#1b2f2d',false);
 else compareMask(c,r,mode==='boost',dx,dy);
 if(map){locator(el,c,r,X,Y,s,ratio);return}
 if(overlay&&!thumb&&mode!=='a'&&mode!=='b'){
  for(const [,,,,x0,y0,x1,y1] of r.layout||[]){
   const dots=[];
   if(x0!==null)dots.push([x0+dx*u,y0+dy*u,red]);
   if(x1!==null)dots.push([x1,y1,blue]);
   for(const [x,y,col] of dots){
    c.beginPath();c.arc(x,y,4*u/s,0,2*Math.PI);c.lineWidth=1.5*u/s;c.strokeStyle=col;c.stroke()
   }
  }
 }
 const p=r.parts[+el.dataset.occ];
 if(p&&mode!=='b'){
  const point=landmark(p.path),shape=new Path2D(p.path||r.a);
  if(point)shape.arc(point[0],point[1],4*u/s,0,Math.PI*2);
  c.strokeStyle='#bd158e';c.lineWidth=2*u/s;c.stroke(shape)
 }
 const pin=read(r).pin;
 if(pin&&!thumb&&mode!=='b'){
  c.beginPath();c.arc(pin[0],pin[1],5*u/s,0,2*Math.PI);
  c.lineWidth=1.5*u/s;c.strokeStyle='white';c.fillStyle='#ad167e';c.fill();c.stroke()
 }
}
const resize=new ResizeObserver(entries=>{for(const e of entries)if(e.target.visible)draw(e.target)});
const observer=new IntersectionObserver(entries=>{for(let item of entries){
 let el=item.target;el.visible=item.isIntersecting;if(el.visible)draw(el)
}}, {rootMargin:'100px'});
function watch(){
 observer.disconnect();resize.disconnect();
 document.querySelectorAll('canvas').forEach(el=>{observer.observe(el);resize.observe(el)})
}
function redraw(){
 syncSpot();
 document.querySelectorAll('canvas[data-thumb="0"]').forEach(el=>{if(el.visible)draw(el)});
 document.querySelectorAll('[data-align]').forEach(el=>el.textContent=alignNote(D.rows[el.dataset.align]))
}
function centerOn([x,y,X,Y]){
 camera={x:(x+X)/2-pageView.x,y:(y+Y)/2-pageView.y,z:Math.min(60,.7*Math.min(pageView.w/Math.max(.025,X-x),pageView.h/Math.max(.03,Y-y)))};
 camera.z=Math.max(1,camera.z);redraw()
}
// Navigation aids use native origin, independent of the zoomed camera.
// Rank 3 × 3 neighbourhoods of the difference in alpha coverage, then
// suppress nearby peaks. These are visual targets, not defect counts.
function regions(r){
 if(r.regions)return r.regions;
 bounds(r);
 const result=[],u=r.f.upm;
 if(r.b!==r.a){
  const [x,y,X,Y]=union([r.old,r.now]),m=32,n=768,k=(n-4)/Math.max(X-x,Y-y,.035);
  function ink(path){return coverage(path,n,n,[k/u,0,0,k/u,2-k*x,2-k*y]).data}
  const a=ink(r.a),b=ink(r.b),scores=new Float64Array(m*m);
  for(let j=0;j<n*n;j++)scores[Math.floor(j%n/24)+m*Math.floor(j/n/24)]+=Math.abs(a[4*j+3]-b[4*j+3]);
  const peaks=[];
  for(let j=0;j<m*m;j++){
   let cx=j%m,cy=Math.floor(j/m),weight=0;
   if(!scores[j])continue;
   for(let iy=Math.max(0,cy-1);iy<=Math.min(m-1,cy+1);iy++)
    for(let ix=Math.max(0,cx-1);ix<=Math.min(m-1,cx+1);ix++)
     weight+=scores[iy*m+ix]*(ix===cx&&iy===cy?2:1);
   peaks.push({cx,cy,weight})
  }
  peaks.sort((a,b)=>b.weight-a.weight);
  const used=[];
  for(const {cx,cy,weight} of peaks){
   if(used.length===6||weight<peaks[0].weight*.008)break;
   if(used.some(([a,b])=>Math.hypot(cx-a,cy-b)<6))continue;
   used.push([cx,cy]);
   const X0=x+((cx+.5)*24-2)/k,Y0=y+((cy+.5)*24-2)/k,d=69/k;
   result.push({box:[X0-d,Y0-d,X0+d,Y0+d],kind:'Ink'})
  }
 }
 if(r.aw!==r.bw)result.push({kind:'Advance',box:[Math.min(r.bw,r.aw)/u,-.055,Math.max(r.bw,r.aw)/u,.055]});
 const anchors=new Set();
 for(const [,,,,x0,y0,x1,y1] of r.layout||[]){
  const key=[x0,y0,x1,y1].join(',');
  if(anchors.has(key)||anchors.size>=3)continue;
  anchors.add(key);
  const xs=[x0,x1].filter(v=>v!==null),ys=[y0,y1].filter(v=>v!==null);
  result.push({kind:'Anchor',box:[Math.min(...xs)/u-.05,Math.min(...ys)/u-.05,Math.max(...xs)/u+.05,Math.max(...ys)/u+.05]})
 }
 return r.regions=result
}
function locationPanel(r){
 const spots=regions(r);
 if(!spots.length)return '';
 return '<div class="locations"><strong>Zoom to change</strong>'+
  '<canvas data-overview="1" data-thumb="1" data-i="'+r.i+'" data-path="o" data-occ="-1" aria-label="Change map at native origin"></canvas>'+
  '<div class="spots">'+spots.map(({box:[x,y,X,Y],kind},n)=>
   btn(n+1,'focusChange('+n+')','compact',kind+' near '+Math.round((x+X)*r.f.upm/2)+', '+Math.round((y+Y)*r.f.upm/2)+' units')).join('')+
  '</div>'+btn('Full glyph','fit()','compact all')+'<small id="spotNote">Native origin</small></div>'
}
function locator(el,c,r,X,Y,s,ratio){
 c.save();c.setTransform(ratio,0,0,ratio,0,0);
 const spots=regions(r);el.markers=[];
 spots.forEach(({box:[x,y,x1,y1]},n)=>{
  let xp=X+(x+x1)*s/2,yp=Y-(y+y1)*s/2;
  el.markers.push([xp,yp]);
  const marked=activeDetail?.spot===n;
  c.beginPath();c.arc(xp,yp,marked?9:7.5,0,Math.PI*2);
  c.lineWidth=1.25;c.strokeStyle='white';c.fillStyle=marked?'#006659':'#223d3b';
  c.fill();c.stroke();c.fillStyle='white';c.font='600 10px system-ui';c.textAlign='center';c.textBaseline='middle';
  c.fillText(n+1,xp,yp+.5)
 });
 c.restore()
}
document.addEventListener('click',e=>{
 const el=e.target.closest('[data-overview]');if(!el?.markers)return;
 const box=el.getBoundingClientRect();
 const distances=el.markers.map(([x,y])=>Math.hypot(x+box.left-e.clientX,y+box.top-e.clientY));
 focusChange(distances.indexOf(Math.min(...distances)))
});
function focusChange(n){
 const r=D.rows[activeDetail.i],spot=regions(r)[n];
 if(!spot)return;
 $('alignment').value=$('detailAlign').value='native';
 $('mode').value=$('detailMode').value='boost';
 if(activeDetail.j>=0)highlight(-1,false);
 activeDetail.spot=n;
 centerOn(spot.box)
}
function syncSpot(){
 const el=$('spotNote');if(!el||!activeDetail)return;
 const r=D.rows[activeDetail.i],n=activeDetail.spot,spot=regions(r)[n];
 el.textContent=spot?spot.kind+' · '+(n+1)+' of '+regions(r).length:'Native origin';
 document.querySelectorAll('.spots button').forEach((a,j)=>a.setAttribute('aria-pressed',n===j));
 const mini=document.querySelector('[data-overview]');if(mini?.visible&&mini.lastSpot!==n){mini.lastSpot=n;draw(mini)}
}
function zoomChanges(i){
 detail(i);
 focusChange(0)
}
let dragging=null,panFrame;
function target(e){return e.target.closest('canvas[data-thumb="0"]')}
document.addEventListener('wheel',e=>{
 let el=target(e);if(!el||!el.view||!(e.ctrlKey||e.altKey))return;
 e.preventDefault();let b=el.getBoundingClientRect();
 zoom(Math.exp(-.003*e.deltaY),(e.clientX-b.left-b.width/2)/el.view.s,-(e.clientY-b.top-b.height/2)/el.view.s)
},{passive:false});
document.addEventListener('pointerdown',e=>{
 const el=target(e);if(!el||!el.view)return;
 if(selectedPin&&el.dataset.path!=='b'&&+el.dataset.i===activeDetail?.i){
  const {s,u,X,Y}=el.view,b=el.getBoundingClientRect();
  setPin([(e.clientX-b.left-X)*u/s,(Y-e.clientY+b.top)*u/s].map(n=>+n.toFixed(2)));return
 }
 el.setPointerCapture(e.pointerId);dragging={x:e.clientX,y:e.clientY,c:{...camera},s:el.view.s}
});
document.addEventListener('pointermove',e=>{
 if(!dragging)return;
 let {x,y,c,s}=dragging;camera.x=c.x-(e.clientX-x)/s;camera.y=c.y+(e.clientY-y)/s;
 if(!panFrame)panFrame=requestAnimationFrame(()=>{panFrame=0;redraw()})
});
for(let name of ['pointerup','pointercancel','lostpointercapture'])document.addEventListener(name,()=>dragging=null);
// Page grid, dependency catalogue and focused inspection.
const btn=(text,fn,cls='action',title='')=>'<button class="'+cls+'" title="'+clean(title)+'" onclick="'+fn+'">'+clean(text)+'</button>';
function cell(r,key,expanded=false,j=-1){
 let w=r.bw===r.aw?r.aw:r.bw+' → '+r.aw;
 const sid=expanded?'detailCell':'cell'+r.i;
 return '<section class="cell '+(focus?.i===r.i&&!expanded?'hit':'')+'" id="'+sid+'">'+
 '<div class="row"><span class="key">'+clean(key)+'</span><span class="state '+(changed(r)?'changed':'')+'">'+clean(r.change)+'</span><span class="grow"></span>'+
 (!expanded&&r.parts.length?btn('Parts '+r.parts.length,'detail('+r.i+',0)'):'')+
 (expanded?'':btn('Inspect','detail('+r.i+')'))+'</div>'+trio(r,j,false,expanded)+
 '<div class="row"><span title="Advance in font units">↔ '+clean(w)+'</span><span data-align="'+r.i+'">'+alignNote(r)+'</span><span class="grow"></span>'+
 (!expanded&&changed(r)?btn('Zoom changes','zoomChanges('+r.i+')','action hot','Inspect regions of added or removed ink at native origin'):'')+
 '</div>'+
 (r.layout?'<details><summary>Mark anchors · '+r.layout.length+'</summary><small>'+r.layout.map(([lookup,subtable,component,category,x0,y0,x1,y1])=>'GPOS '+lookup+'.'+subtable+' · component '+component+' · class '+category+'<br>'+(x0===null?'Added':('('+x0+', '+y0+') →'))+' '+(x1===null?'removed':('('+x1+', '+y1+')'))).join('<br>')+'</small></details>':'')+
 '<div class="decide"><label><input type="checkbox" data-check="'+r.i+'" '+(checked(r)?'checked':'')+' onchange="decide(D.rows['+r.i+'],this.checked)">Refine further</label>'+
 '<span class="'+(known(r)?'key':'state')+'" data-state="'+r.i+'">'+status(r)+'</span></div>'+
 '<textarea aria-label="Comment on '+clean(r.id)+'" placeholder="Comment…" rows="1" data-comment="'+r.i+'" oninput="markComment(this)">'+clean(comment(r))+'</textarea></section>'
}
function grid(rows,family){
 let text=family==='Text',out='';
 let realCuts=text?cuts:uniq([...cuts,...rows.map(r=>r.f.cut)]).filter(c=>D.faces.some(f=>f.family===family&&f.cut===c));
 if(!realCuts.length)return '';
 out='<section><div class="grid head"><div>'+family+'</div>'+styles.map((s,i)=>'<div><b>'+('RIBO'[i])+'</b> '+s+'</div>').join('')+'</div>';
 for(const cut of realCuts){
  let d=cuts.indexOf(cut)+1;
  out+='<div class="grid"><div class="cut"><b>'+(text?d:'M'+(d||''))+'</b>'+clean(cut)+'</div>';
  for(let s=0;s<4;s++){
   let r=rows.find(r=>r.f.family===family&&r.f.cut===cut&&r.f.style===styles[s]);
   out+=r?cell(r,(text?'':'M ')+(d||'')+' '+'RIBO'[s],false,focus?.i===r.i?focus.j:-1):
   '<div class="cell miss">— Missing</div>'
  }
  out+='</div>'
 }
 return out+'</section>'
}
function page(preserve=false){
 let rows=byLogical.get(current);pageView=view(rows);
 clearKey();$('name').textContent=current;
 const base=current.split('.')[0],sibling=$('baseForm');
 sibling.hidden=base===current||!byLogical.has(base);
 sibling.textContent=sibling.hidden?'':'View '+base;
 sibling.onclick=()=>go(base,-1,-1,true);
 let cps=uniq(rows.map(r=>r.unicode).filter(Boolean)).join(' · ');
 $('code').textContent=cps.length>40?cps.slice(0,39)+'…':cps||'Unencoded';$('code').title=cps;
 let text=rows.some(r=>r.f.family==='Text');
 let math=rows.some(r=>r.f.family==='Math');
 $('paper').innerHTML=(!text?'<h3>Math only</h3>':'')+
 (text?grid(rows,'Text'):'')+(math?grid(rows,'Math'):'<p class="muted">No corresponding Math instance.</p>')+
 '<section id="links"><h2>Related drawings</h2></section>';
 if(!preserve)$('main').scrollTo(0,0);
 related(rows);sync();watch()
}
function linked(i,j=-1){let r=D.rows[i];go(r.logical,i,j,true)}
function related(rows){
 let base=current.split('.')[0];
 let groups=new Map(),seen=new Set();
 function add(group,r,j=-1){
  if(!r||r.logical===current||seen.has(r.id+'/'+j))return;
  seen.add(r.id+'/'+j);bucket(groups,group,[r,j])
 }
 for(let [r,j] of reverse.get(current)||[])add('Uses this form',r,j);
 for(let name of pages)if(name.split('.')[0]===base)for(let r of byLogical.get(name))add('Named variants',r);
 for(const r of rows){
  for(const obj of r.similar){
   let name=typeof obj==='string'?obj:obj.logical;
   const match=byLogical.get(name)||[];
   for(let item of match)if(item.face===r.face||!match.some(x=>x.face===r.face))add(obj.reason||'Design comparisons',item)
  }
  for(let p of r.parts)for(let [item,j] of byPart.get(p.part)||[])if(item.face===r.face&&item.logical!==current&&!item.uses.includes(current)&&p.part!==p.of)
   add('Shared role · '+p.part,item,j)
 }
 if(!groups.size)$('links').insertAdjacentHTML('beforeend','<p>No linked comparisons in this catalogue.</p>');
 for(let [heading,items] of groups){
  const g=document.createElement('details');g.innerHTML='<summary><strong>'+clean(heading)+'</strong> · '+fmt(items.length)+' occurrences</summary>';
  g.style.cssText='border-bottom:1px solid #ccd5cf;padding:12px 0;cursor:pointer';
  const body=document.createElement('div');g.append(body);$('links').append(g);
  g.ontoggle=()=>{if(g.open&&!body.children.length)tiles(body,items)};
  if(heading==='Uses this form'||heading==='Named variants'||(groups.size===1))g.open=true
 }
}
function tiles(container,items,start=0){
 const n=12;
 container.innerHTML='<div class="tiles">'+items.slice(start,start+n).map(([r,j])=>'<div class="panel">'+
 btn(r.logical,'linked('+r.i+','+j+')')+
 '<small>'+clean(label(r.f))+'</small>'+trio(r,j,true)+
 '<small>'+clean(j<0?'Whole drawing · '+r.change:r.parts[j].role+' · '+r.parts[j].id)+'</small></div>').join('')+'</div>'+
 '<div class="row"><button class="prior">Previous</button><span>'+fmt(start+1)+'–'+fmt(Math.min(start+n,items.length))+' / '+fmt(items.length)+'</span><button class="more">Next</button></div>';
 for(let [sel,move] of [['.prior',-n],['.more',n]]){
  const b=container.querySelector(sel);b.disabled=start+move<0||start+move>=items.length;
  b.onclick=()=>{tiles(container,items,start+move);container.scrollIntoView({block:'nearest'})}
 }
 watch()
}
function openModal(title,html){
 $('title').textContent=title;$('inside').innerHTML=html;
 if(!$('modal').open)$('modal').showModal();
 $('modal').scrollTo(0,0);watch()
}
function dismiss(){
 flip(false);selectedPin=false;activeDetail=null;$('modal').close();$('inside').replaceChildren();watch();redraw()
}
function catalogue(){
 let parts=byLogical.get(current).flatMap(r=>r.parts.map((p,j)=>[r,j]));
 openModal(current+' · Occurrences','<p>Choose an occurrence to see the editable source, build users and design comparisons. Magenta traces the mapped span, or the entire form for a whole-drawing record.</p><div id="partTiles"></div>');
 if(parts.length)tiles($('partTiles'),parts);else $('partTiles').textContent='No mapped parts.'
}
function sourceList(src){
 let keys=new Set([src]);for(const k of keys)for(const child of dependents.get(k)||[])keys.add(child);
 return [...keys].slice(1).flatMap(k=>bySource.get(k)||[])
}
function setPin(xy){
 if(!activeDetail)return;
 let r=D.rows[activeDetail.i];edit(r).pin=xy;selectedPin=false;
 for(let j=0;j<2;j++)$('xy'+j).value=xy?.[j]??'';
 $('pin').textContent=xy?'Move pin':'Place pin';refresh();redraw()
}
function manualPin(){
 let xy=[$('xy0').valueAsNumber,$('xy1').valueAsNumber];
 if(xy.every(Number.isFinite))setPin(xy);else alert('Enter two coordinates in after-glyph font units.')
}
function highlight(j,move=true){
 const i=activeDetail.i,r=D.rows[i],p=r.parts[j];activeDetail.j=j;activeDetail.spot=null;focus={i,j};
 for(const el of document.querySelectorAll('canvas[data-i="'+i+'"][data-thumb="0"]'))el.dataset.occ=j;
 $('picker').value=j;
 let info=$('partInfo');
 if(!p){info.innerHTML='';if(move)fit();return}
 const direct=bySource.get(p.source)||[], indirect=sourceList(p.source), designs=byPart.get(p.part)||[];
 let fields=['of','parameters','exceptions','transform','location','note'].filter(k=>p[k]&&datum(p[k]));
 info.innerHTML='<h3>'+clean(p.role)+'</h3><p>Occurrence <code>'+clean(p.id)+'</code> · '+(landmark(p.path)?'Contour landmark':p.path?'Mapped span':'Whole drawing')+'</p>'+
 '<p>Editable source <code>'+clean(p.source?'src/'+p.source:'No source recorded')+'</code></p>'+
 (D.profiles?.[p.source]!=null?'<p>Source parameters <code data-profile>'+clean(datum(D.profiles[p.source]))+'</code></p>':'')+
 fields.map(k=>'<p><b>'+clean(k)+'</b> '+clean(datum(p[k]))+'</p>').join('')+
 (p.of&&byLogical.has(p.of)?btn('Open '+p.of,'linked('+(byLogical.get(p.of).find(a=>a.face===r.face)||byLogical.get(p.of)[0]).i+')'):'')+
 (conflicts.has(p.source)?'<p class="alert">This source has opposing decisions. Inspect both contexts before making a shared edit.</p>':'');
 for(const [name,rows] of [['Build users · exact source',direct],['Indirect build users',indirect],['Design comparisons · '+p.part,designs]]){
  if(!rows.length)continue;
  const block=document.createElement('details');block.style.cssText='margin:13px 0';
  block.innerHTML='<summary style="cursor:pointer"><b>'+clean(name)+'</b> · '+fmt(rows.length)+' occurrences</summary><div></div>';
  block.ontoggle=()=>{if(block.open&&!block.lastChild.children.length)tiles(block.lastChild,rows)};
  info.append(block);if(name.startsWith('Build users'))block.open=true
 }
 if(move&&p.path){
  const pt=landmark(p.path);
  if(pt)centerOn([pt[0]-65,pt[1]-65,pt[0]+65,pt[1]+65].map(x=>x/r.f.upm));
  else centerOn(bbox(p.path,r.f.upm))
 }else if(move)fit();else redraw()
}
function detail(i,j=-1){
 let r=D.rows[i],pin=read(r).pin||[];
 if(!r.parts[j])j=-1;
 activeDetail={i,j};selectedPin=false;
 openModal(r.logical+' · '+label(r.f),
 '<div class="row">'+btn('−','zoom(1/1.5)','compact')+btn('+','zoom(1.5)','compact')+btn('Fit','fit()','compact')+
 '<select id="detailMode" aria-label="Overlay mode" onchange="$(\'mode\').value=this.value;redraw()">'+$('mode').innerHTML+'</select>'+
 '<button class="compact" data-flip title="Hold to swap After with Before (F)">Hold to flip <kbd>F</kbd></button>'+
 '<select id="detailAlign" aria-label="Alignment" onchange="$(\'alignment\').value=this.value;redraw()">'+$('alignment').innerHTML+'</select>'+
 '<span class="legend"><i></i>Removed <i></i>Added <i></i>Part</span><span class="grow"></span>'+
 btn('Confirm this choice','decide(D.rows['+i+'],checked(D.rows['+i+']))','solid')+'</div>'+
 '<div class="wideview">'+cell(r,r.name,true,j)+'</div>'+
 '<div class="row" style="margin:9px 0"><button id="pin">'+(pin.length?'Move pin':'Place pin')+'</button>'+
 [0,1].map(k=>'<label>'+('xy'[k])+' <input type="number" step="any" id="xy'+k+'" value="'+(pin[k]??'')+'" style="width:95px"></label>').join('')+
 btn('Set coordinates','manualPin()','compact')+btn('Clear','setPin(null)')+
 '<span class="muted">After · font units · y up · '+r.f.upm+' units/em</span></div>'+
 '<p><code>'+clean(r.id)+'</code>'+(r.findings.length?' · Findings '+clean(r.findings.join(', ')):'')+'</p>'+
 '<div class="row"><label for="picker">Highlight</label><select id="picker"><option value="-1">Whole glyph</option>'+
 r.parts.map((p,k)=>'<option value="'+k+'">'+(k+1)+' · '+clean(p.role+' · '+p.part)+'</option>').join('')+'</select>'+
 btn('Attach selected part to comment','attachPart()','compact')+'<span id="attached"></span></div><div id="partInfo"></div>');
 $('detailMode').value=$('mode').value;$('detailAlign').value=$('alignment').value;
 $('pin').onclick=()=>{selectedPin=!selectedPin;$('pin').textContent=selectedPin?'Click After or Overlay · Cancel':'Place pin'};
 $('picker').onchange=()=>highlight(+$('picker').value);
 $('attached').textContent=read(r).occurrence||'';
 highlight(j)
}
function attachPart(){
 const {i,j}=activeDetail,r=D.rows[i],p=r.parts[j];
 edit(r).occurrence=p?.id||'';$('attached').textContent=read(r).occurrence;save()
}
function conflictsDialog(){
 let entries=[...conflicts];
 openModal('Shared sources · opposing choices','<p>No decision propagates to another instance. Compare each affected use before changing the shared construction.</p><select id="conflictPicker">'+
 entries.map(([s],j)=>'<option value="'+j+'">'+clean(s)+'</option>').join('')+'</select><h3>Retain</h3><div id="retains"></div><h3>Refine</h3><div id="refines"></div>');
 $('conflictPicker').onchange=()=>{
  let [src,groups]=entries[+$('conflictPicker').value];
  groups.forEach((group,j)=>tiles($(j?'refines':'retains'),bySource.get(src).filter(([r])=>group.has(r))))
 };$('conflictPicker').onchange()
}
// CSV is intentionally literal. Never interpret comments as spreadsheet formulas.
const fields=['schema','proof_revision','before_build_sha256','after_build_sha256','before_face_sha256','after_face_sha256',
 'logical_id','instance_id','glyph_name','unicode_sequence','family','cut','style','change_status','review_status',
 'refine_further','decision','comment','part_ids','occurrence_ids','comment_occurrence','pin_x','pin_y','pin_space',
 'finding_ids','source_ids','manifest','drawing_sha256','conflicting_sources'];
function csvLine(cells){return cells.map(x=>'"'+String(x??'').replaceAll('"','""')+'"').join(',')+'\r\n'}
function exportCSV(){
 let chunks=['\ufeff',csvLine(fields)],chunk='';
 for(const r of D.rows){
  let f=r.f,s=read(r),ids=uniq(r.parts.map(p=>p.source).filter(Boolean));
  let pointer=encodeURIComponent(r.id.replaceAll('~','~0').replaceAll('/','~1'));
  chunk+=csvLine(['intreccio-2',D.revision,D.before,D.after,f.before,f.after,r.logical,r.id,r.name,r.unicode,
   f.family,f.cut,f.style,r.change,known(r)?'reviewed':'pending',checked(r)?'true':'false',
   known(r)?(checked(r)?'refine':'retain'):'pending',comment(r),JSON.stringify(uniq(r.parts.map(p=>p.part))),
   JSON.stringify(r.parts.map(p=>p.id)),s.occurrence,s.pin?.[0],s.pin?.[1],'after glyph origin; x right; y up; '+f.upm+' units/em',
   JSON.stringify(r.findings),JSON.stringify(ids),'catalogue/manifest.json#/'+pointer,r.fingerprint,JSON.stringify(ids.filter(src=>conflicts.has(src)))]);
  if(chunk.length>250000){chunks.push(chunk);chunk=''}
 }
 chunks.push(chunk);const url=URL.createObjectURL(new Blob(chunks,{type:'text/csv;charset=utf-8'}));
 let a=document.createElement('a');a.href=url;a.download='Intreccio-'+D.after.slice(0,10)+'-review.csv';a.click();
 setTimeout(()=>URL.revokeObjectURL(url),60000);tell('Exported all '+fmt(D.rows.length)+' instances.')
}
function* parseCSV(text){
 let i=text.charCodeAt(0)===65279?1:0;
 while(i<text.length){
  let row=[];
  for(;;){
   let s='';
   if(text[i]==='"'){
    i++;
    for(;;){
     let pos=text.indexOf('"',i);if(pos===-1)throw Error('Unclosed quoted field.');
     s+=text.slice(i,pos);i=pos+1;
     if(text[i]!=='"')break;
     i++;s+='"'
    }
   }else{
    let start=i;
    while(i<text.length&&![',','\n','\r'].includes(text[i]))i++;
    s=text.slice(start,i)
   }
   row.push(s);
   if(text[i]===','){i++;continue}
   if(i<text.length&&!['\r','\n'].includes(text[i]))throw Error('Unexpected CSV field separator.');
   if(text[i]==='\r')i++;if(text[i]==='\n')i++;
   break
  }
  if(row.length>1||row[0]!=='')yield row
 }
}
async function importCSV(file){
 try{
  let records=parseCSV(await file.text()),head=records.next().value;
  if(!head||!fields.every(k=>head.includes(k)))throw Error('Use an Intreccio v2 review export.');
  let incoming={},seen=new Set(),revision=null,cross=false,queue=[],verified=[];
  for(const row of records){
   if(row.length!==head.length)throw Error('Wrong number of fields on record '+(seen.size+1));
   const item={};head.forEach((k,i)=>item[k]=row[i]);
   const key=item.instance_id,r=byId.get(key);
   if(item.schema!=='intreccio-2'||seen.has(key))throw Error('Unexpected schema or duplicate '+key);
   seen.add(key);
   let rev=JSON.stringify([item.proof_revision,item.before_build_sha256,item.after_build_sha256]);
   if(revision&&revision!==rev)throw Error('Mixed builds.');
   revision=rev;cross=rev!==JSON.stringify([String(D.revision),D.before,D.after]);
   let matched=r&&item.logical_id===r.logical&&item.drawing_sha256===r.fingerprint&&
      (!item.comment_occurrence||r.parts.some(p=>p.id===item.comment_occurrence));
   let pin=null;
   if(item.pin_x!==''||item.pin_y!==''){
    if(!item.pin_x||!item.pin_y||![+item.pin_x,+item.pin_y].every(Number.isFinite))throw Error('Invalid pin in '+key);
    pin=[+item.pin_x,+item.pin_y]
   }
   if(cross){
    if(item.comment||pin){
     let rec={instance:key,comment:item.comment,pin,occurrence:item.comment_occurrence};
     if(matched&&r&&!(comment(r)||read(r).pin))verified.push(rec);else queue.push(rec)
    }
    continue
   }
   if(!matched||r.f.before!==item.before_face_sha256||r.f.after!==item.after_face_sha256)throw Error('Identity mismatch on '+key);
   let check=item.refine_further==='true',reviewed=item.review_status==='reviewed';
   if(!['true','false'].includes(item.refine_further)||!['reviewed','pending'].includes(item.review_status)||
     item.decision!==(reviewed?(check?'refine':'retain'):'pending'))throw Error('Inconsistent decision on '+key);
   if(reviewed||item.comment||item.comment_occurrence||pin)incoming[r.i]={checked:reviewed&&check,reviewed,comment:item.comment,pin,occurrence:item.comment_occurrence}
  }
  if(!revision)throw Error('No records.');
  if(cross){
   if(!confirm('Different proof. No decisions will transfer. Copy '+verified.length+' comments or pins with identical instance, drawing and occurrence locations? '+queue.length+' others will be listed in Guide for manual reconciliation.'))return;
   for(let x of verified)Object.assign(edit(byId.get(x.instance)),{comment:x.comment,pin:x.pin,occurrence:x.occurrence});
   importQueue.push(...queue);
  }else{
   if(seen.size!==D.rows.length)throw Error('Incomplete review export. Expected '+D.rows.length+' rows.');
   if(!confirm('Replace current progress for all '+fmt(D.rows.length)+' instances with this complete CSV?'))return;
   states=incoming
  }
  refresh();page();if(queue.length)guide();else tell('CSV imported.')
 }catch(e){alert('Import stopped. '+e.message)}
}
function guide(){
 openModal('Intreccio · Review guide','<div class="docs">'+
 '<p><b>'+clean(D.revision)+'</b> · '+fmt(D.rows.length)+' instances · '+fmt(pages.length)+' glyphs · '+D.faces.length+' faces</p>'+
 '<h3>Spot changes</h3><p>Press <kbd>C</kbd> for changed drawings. Hold <kbd>F</kbd> or the flip button to put Before in the middle panel. Release to see After at exactly the same position and size.</p>'+
 '<p>In <b>Highlight</b>, orange means removed and blue means added. Shared ink appears pale grey. Colour is amplified and spreads one screen pixel so thin changes stay visible. Use <b>Exact overlay</b> to see unamplified differences or <b>Outlines</b> to trace the edges. Circles mark changed anchors.</p>'+
 '<p><b>Zoom changes</b> opens a close-up of the strongest change. Select other numbers on the map or below it. The map suggests places to inspect and can miss very small changes. It uses the native origin. <b>Full glyph</b> restores the overall view.</p>'+
 '<h3>Read the proof</h3><p>Solid lines mark baseline and origin. The dashed line shows advance. Each page uses one shared em scale. Drag a drawing to pan. Use Control or Alt + wheel, + / −, or the arrow keys on a focused drawing. Fit resets the camera. Align ink minima translates Before horizontally and vertically until the two lower-left ink bounds coincide. The reported shift uses font units. Metric guides stay native.</p>'+
 '<p>Inspect opens an enlarged drawing. Select a part to highlight its final position. Pin with a click on After or Overlay, or enter its coordinates. Attach a part separately to link an exact occurrence to your note.</p>'+
 '<h3>Navigate</h3><p>Search names, literal characters, U+ codes, face names, part labels or source keys. Prefix = for an exact, case-sensitive name. Filters select instances. Matching pages keep the entire family visible. A dot means changed, a flag means a confirmed refinement, a tick means every instance on that page has been reviewed, and a pencil marks a comment. Back restores linked pages.</p>'+
 '<p>[ and ] move through the selection. Type 1–4 then R, I, B or O to toggle a text instance. Prefix M for Math. Escape cancels. Shortcuts pause inside inputs.</p>'+
 '<h3>Record choices</h3><p>Every box starts unchecked and pending. Toggling confirms that instance. Confirming an untouched box retains that drawing. Confirm page confirms all real cells on the page including Math, regardless of filters. Confirm matching acts only on exact filter matches. Checked and reviewed requests refinement. Unchecked and reviewed retains the drawing. Comments alone leave choices pending. Conflicts indicate opposite choices sharing a source and need local review.</p>'+
 '<p>Export saves all instances including pending rows. Keep the CSV as a backup. Open it as plain UTF-8 text to avoid spreadsheet formula interpretation or rewriting identifiers. Progress also uses local storage when available. Import restores a complete export for this revision after confirmation. Other revisions can transfer only verified comments and pins with explicit consent.</p>'+
 '<h3>Build identity</h3><p>Before <code>'+clean(D.before)+'</code></p><p>After <code>'+clean(D.after)+'</code></p>'+
 (importQueue.length?'<h3>Manual reconciliation</h3><p>These notes were not applied. Keep the original CSV.</p>'+importQueue.map(x=>'<pre style="white-space:pre-wrap">'+clean(JSON.stringify(x,null,2))+'</pre>').join(''):'')+'</div>')
}
function clearKey(){
 key='';clearTimeout(keyTimer);$('keys').textContent='1–4 then R I B O';$('keys').classList.remove('live')
}
function pending(k){
 key=k;$('keys').textContent=k+' … Esc cancels';$('keys').classList.add('live');
 clearTimeout(keyTimer);keyTimer=setTimeout(clearKey,5000)
}
document.addEventListener('keydown',e=>{
 if(e.isComposing||e.keyCode===229||e.altKey||e.metaKey||e.ctrlKey||e.repeat||
   e.target.closest('input,textarea,select,[contenteditable]'))return;
 const k=e.key.toUpperCase();
 if((k==='F'||((k===' '||k==='ENTER')&&e.target.closest('[data-flip]')))&&(!$('modal').open||activeDetail)){
  e.preventDefault();flip(true);return
 }
 const moves={ARROWLEFT:[-.1,0],ARROWRIGHT:[.1,0],ARROWUP:[0,.1],ARROWDOWN:[0,-.1]};
 if(target(e)&&moves[k]){
  e.preventDefault();camera.x+=moves[k][0]/camera.z;camera.y+=moves[k][1]/camera.z;redraw();return
 }
 if(['+','=','-','0'].includes(k)){e.preventDefault();if(k==='0')fit();else zoom(k==='-'?1/1.5:1.5);return}
 if($('modal').open)return;
 if(k==='ESCAPE')clearKey();
 if(k==='C'){e.preventDefault();clearKey();$('changedOnly').click();return}
 if(k==='['||k===']'){e.preventDefault();step(k==='['?-1:1)}
 if(k==='M')pending('M');
 else if(/^[1-4]$/.test(k))pending((key.startsWith('M')?'M':'')+k);
 else if(key&&/^[RIBO]$/.test(k)){
  let family=key.startsWith('M')?'Math':'Text',d=key.slice(-1);
  let r=byLogical.get(current).find(r=>r.f.family===family&&r.f.cut===cuts[+d-1]&&r.f.style===styles['RIBO'.indexOf(k)]);
  clearKey();if(!r){tell('No instance in this cell.');return}
  decide(r,!checked(r));$('cell'+r.i).scrollIntoView({block:'nearest',inline:'nearest'});tell(label(r.f)+' · '+status(r))
 }
});
document.addEventListener('focusin',e=>{if(e.target.closest('input,textarea,select'))clearKey()});
$('query').oninput=()=>filter();
$('changedOnly').onclick=()=>{
 $('change').value=$('change').value==='changed'?'':'changed';
 filter()
};
for(const k of ['face','status','change'])$(k).onchange=()=>filter();
$('list').onscroll=drawList;
$('browse').onclick=()=>$('workspace').classList.toggle('hide');
$('reset').onclick=()=>{
 if(!confirm('Clear every decision, comment, pin and reconciliation entry for this proof on this device? This affects all '+fmt(D.rows.length)+' instances, including hidden ones.'))return;
 states={};importQueue=[];refresh();page();tell('All choices are pending.')
};
$('export').onclick=exportCSV;$('import').onclick=()=>$('file').click();
$('file').onchange=()=>{if($('file').files.length)importCSV($('file').files[0]);$('file').value=''};
$('bulk').onclick=()=>{
 if(confirm('Confirm the displayed checkbox states for the '+fmt(selection.length)+' matching instances across '+fmt(chosen.length)+' pages? Untouched boxes will be confirmed as retained. Nonmatching cells stay unchanged.'))confirmRows(selection)
};
$('confirm').onclick=()=>confirmRows(byLogical.get(current));
$('next').onclick=()=>step(1);$('prev').onclick=()=>step(-1);$('back').onclick=back;
$('plus').onclick=()=>zoom(1.5);$('minus').onclick=()=>zoom(1/1.5);$('fit').onclick=fit;
$('mode').onchange=$('alignment').onchange=redraw;
$('catalogue').onclick=catalogue;$('related').onclick=()=>$('links').scrollIntoView({block:'start'});
$('close').onclick=dismiss;$('modal').oncancel=e=>{e.preventDefault();dismiss()};
$('conflicts').onclick=conflictsDialog;$('help').onclick=guide;
new ResizeObserver(()=>{$('main').style.setProperty('--bar',$('bar').offsetHeight+'px')}).observe($('bar'));
async function boot(){
 $('workspace').inert=true;document.querySelector('header').inert=true;
 try{
  let b64=$('data').textContent;const lines=$('data').dataset.rows==='lines';
  let bytes=Uint8Array.fromBase64?Uint8Array.fromBase64(b64):Uint8Array.from(atob(b64),c=>c.charCodeAt(0));
  $('data').remove();
  const raw=new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'));
  if(lines){
   const reader=raw.pipeThrough(new TextDecoderStream()).getReader();
   let rest='';
   for(;;){
    const {value,done}=await reader.read();if(done)break;
    const rows=(rest+value).split('\n');rest=rows.pop();
    for(const line of rows){
     if(!D){D=JSON.parse(line+']}');continue}
     D.rows.push(JSON.parse(line[0]===','?line.slice(1):line))
    }
   }
   if(rest.trim()!==']}')throw Error('The drawing archive is incomplete.')
  }else D=await new Response(raw).json();
  initialize();
  $('workspace').inert=false;document.querySelector('header').inert=false;document.body.dataset.ready='yes'
 }catch(e){$('name').textContent='Cannot open proof. Use a modern browser with gzip streams. '+e.message;console.error(e)}
}
boot()
