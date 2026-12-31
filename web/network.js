'use strict';
// DOM nodes are keyboard accessible. Edges and nodes share one transform.
function mountMap(host,c,related,edges){
 if(!host)return
 const ls=[],nodes=[]
 const add=(name,a,v,type,x,y,tip,parent=0,caption='')=>{
  const i=nodes.length;nodes.push({name,a,v,type,x,y,tip,caption});if(i)ls.push([parent,i]);return i
 }
 const tags=unitTopics.get(c.id)||[]
 const title=tags.includes(topic)?topic:tags[0]
 const top=edges?.filter(e=>e.start===c.title)||[]
 if(top.length===2&&edges.length>=3){
  add(c.title,'read',c.id,'center',180,40)
  top.forEach((e,i)=>{
   const x=95+170*i,idx=add(e.end,'localTopic',e.end,'term',x,128,e.quote,0,e.relation)
   edges.filter(f=>f.start===e.end).slice(0,2).forEach((f,j)=>add(f.end,'localTopic',f.end,'item',x,220+j*85,f.quote,idx,f.relation))
  })
 }else{
  add(title||cut(c.label||c.title,12),'hub','','center',180,167,title||c.title)
  const picks=[]
  if(title)picks.push([cut(c.label||c.title,12),'read',c.id,'item',c.label||c.title,'当前 · '+c.loc])
  const terms=tags.filter(t=>t!==title&&t!==c.title).slice(0,3)
  const peers=related.filter(r=>r.common.includes(title)).slice(0,Math.min(3,4-terms.length))
  for(const {other:r,common} of peers)picks.push([cut(r.label||r.title,12),'read',r.id,'item',r.loc+' · '+(r.label||r.title)+' · 共同考点：'+common.join('、'),r.loc])
  terms.forEach(t=>picks.push([cut(t,12),'localTopic',t,'term',t,'本题考点']))
  if(c.note||c.wrong)picks.push([c.wrong?'我的错题':'私人批注','read',c.id,'personal',c.loc,'学习记录'])
  else picks.push([cut(doc(c.doc).name.replace(/\.[^.]+$/,''),7),'openDoc',c.doc,'paper',doc(c.doc).name,'资料'])
  const slots=[[180,36],[180,304],[75,106],[285,234],[75,234],[285,106]]
  picks.slice(0,6).forEach(([n,a,v,k,tip,caption],i)=>add(n,a,v,k,...slots[i],tip,0,caption))
 }
 host.innerHTML='<div class="world"><svg width="360" height="340" class="wires" aria-hidden="true">'+ls.map(()=>'<line/>').join('')+'</svg>'+nodes.map(n=>B(n.a,(n.caption?'<small>'+E(n.caption)+'</small>':'')+'<b>'+E(cut(n.name,15))+'</b>','','point '+n.type,n.v,n.tip||n.name)).join('')+'</div>'
 const world=host.firstChild,buttons=[...host.querySelectorAll('.point')],wires=[...host.querySelectorAll('line')]
 const pointers=new Map()
 let pinch=null
 let scale=1,x=0,y=0,zoom=1,drag=null,suppress=false
 const orig=nodes.map(n=>[n.x,n.y])
 function draw(){
  world.style.transform='translate('+x+'px,'+y+'px) scale('+scale+')'
  buttons.forEach((el,i)=>{el.style.left=nodes[i].x+'px';el.style.top=nodes[i].y+'px'})
  ls.forEach(([a,b],i)=>{const line=wires[i];for(let k of ['x','y']){line.setAttribute(k+'1',nodes[a][k]);line.setAttribute(k+'2',nodes[b][k])}})
  host.parentElement.querySelector('.level').textContent=Math.round(zoom*100)+'%'
 }
 function fit(reset=false){
  if(reset)orig.forEach(([a,b],i)=>{nodes[i].x=a;nodes[i].y=b})
  zoom=1;scale=Math.min(host.clientWidth/360,host.clientHeight/340,1.45)
  x=(host.clientWidth-360*scale)/2;y=(host.clientHeight-340*scale)/2;draw()
 }
 function resize(f,cx=host.clientWidth/2,cy=host.clientHeight/2){
  const z=Math.min(3.5,Math.max(.45,zoom*f)),ratio=z/zoom
  scale*=ratio;x=cx+(x-cx)*ratio;y=cy+(y-cy)*ratio;zoom=z;draw()
 }
 host.parentElement.querySelectorAll('[data-map]').forEach(b=>b.onclick=()=>{
  switch(b.dataset.map){
   case 'reset':fit(true);break
   case 'expand':host.parentElement.classList.toggle('expanded');fit();break
   default:resize(Number(b.dataset.map))
  }
 })
 host.addEventListener('wheel',e=>{
  e.preventDefault();const r=host.getBoundingClientRect()
  resize(Math.exp(-e.deltaY*.00165),e.clientX-r.left,e.clientY-r.top)
 },{passive:false})
 host.onpointerdown=e=>{
  if(e.button!==0)return
  if(e.pointerType==='touch'){
   pointers.set(e.pointerId,[e.clientX,e.clientY])
   if(pointers.size===2){
    const [[a,b],[c,d]]=[...pointers.values()]
    pinch={distance:Math.hypot(a-c,b-d),cx:(a+c)/2,cy:(b+d)/2}
    pointers.forEach((_,id)=>host.setPointerCapture(id));drag=null;suppress=true;return
   }
  }
  if(drag||pinch)return
  const i=buttons.indexOf(e.target.closest('.point'))
  drag={id:e.pointerId,i,a:e.clientX,b:e.clientY,x:i<0?x:nodes[i].x,y:i<0?y:nodes[i].y,moved:false}
  suppress=false
 }
 host.onpointermove=e=>{
  if(pinch&&pointers.has(e.pointerId)&&pointers.size===2){
   pointers.set(e.pointerId,[e.clientX,e.clientY])
   const [[a,b],[c,d]]=[...pointers.values()],distance=Math.hypot(a-c,b-d),cx=(a+c)/2,cy=(b+d)/2,r=host.getBoundingClientRect()
   x+=cx-pinch.cx;y+=cy-pinch.cy;resize(distance/Math.max(1,pinch.distance),cx-r.left,cy-r.top)
   pinch={distance,cx,cy};return
  }
  if(!drag||drag.id!==e.pointerId)return
  const dx=e.clientX-drag.a,dy=e.clientY-drag.b
  if(!drag.moved&&Math.hypot(dx,dy)<4)return
  if(!drag.moved){host.setPointerCapture(drag.id);drag.moved=true;host.classList.add('moving')}
  if(drag.i<0){x=drag.x+dx;y=drag.y+dy}
  else{nodes[drag.i].x=drag.x+dx/scale;nodes[drag.i].y=drag.y+dy/scale}
  draw()
 }
 host.onpointercancel=host.onpointerup=e=>{
  pointers.delete(e.pointerId)
  if(pinch){if(pointers.size===0){pinch=null;host.classList.remove('moving');setTimeout(()=>suppress=false,150)}return}
  if(!drag||drag.id!==e.pointerId)return
  suppress=drag.moved;host.classList.remove('moving');drag=null
  setTimeout(()=>suppress=false,100)
 }
 host.addEventListener('click',e=>{if(suppress){e.stopPropagation();e.preventDefault()}},true)
 host.onpointerleave=e=>{if(drag&&!drag.moved&&e.pointerType==='mouse')drag=null}
 host.onkeydown=e=>{
  if(e.key==='+'||e.key==='=')resize(1.2)
  if(e.key==='-')resize(.83)
  if(e.key==='0')fit(true)
  if(e.key==='Escape'){host.parentElement.classList.remove('expanded');fit()}
 }
 fit()
 let lastSize=host.clientWidth+'x'+host.clientHeight
 host.saveLayout=()=>({zoom,x,y,points:nodes.map(n=>[n.name,n.x,n.y]),size:lastSize})
 host.loadLayout=s=>{
  if(lastSize!==s.size||nodes.length!==s.points.length||nodes.some((n,i)=>s.points[i][0]!==n.name))return
  nodes.forEach((n,i)=>{n.x=s.points[i][1];n.y=s.points[i][2]})
  scale=scale/zoom*s.zoom;zoom=s.zoom;x=s.x;y=s.y;draw()
 }
 const observer=new ResizeObserver(()=>{
  if(!host.isConnected){observer.disconnect();return}
  const size=host.clientWidth+'x'+host.clientHeight
  if(size!==lastSize){lastSize=size;fit()}
 })
 observer.observe(host)
}
function mapHtml(){
 const ctl=(v,caption,label)=>'<button type="button" data-map="'+v+'" aria-label="'+label+'" title="'+label+'">'+caption+'</button>'
 return '<div class="mapbox"><div class="between mapbar"><b>'+I('graph')+' 知识网络</b>'+ctl('expand','⤢','展开或收起知识网')+'</div><div class="map" tabindex="0" aria-label="知识网络，可拖动和缩放"></div><div class="between mapfoot"><small>拖动节点或画布 · 滚轮缩放</small><div>'+ctl('.8','−','缩小')+'<span class="level">100%</span>'+ctl('1.25','＋','放大')+ctl('reset',I('rotate'),'复位')+'</div></div></div>'
}
document.addEventListener('keydown',e=>{if(e.key==='Escape')document.querySelector('.mapbox.expanded')?.classList.remove('expanded')})
