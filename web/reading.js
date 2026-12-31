'use strict'
// Images remain unmodified. Rotate the cropped viewport, not the entire split page.
function photoTools(part,i,large=false){
 const id=part.id+'|'+i
 const ctl=(action,label,icon,tip)=>B(action,label,icon,'pic-action',id,tip)
 return '<div class="pic-tools" data-pic="'+id+'"><small class="pic-state" aria-live="polite"></small>'+
 ctl('turnLeft','左转','rotate','向左旋转 90°')+ctl('turnRight','右转','rotate','向右旋转 90°')+
 ctl('resetPic','复位','','恢复文档方向')+(large?ctl('zoomPic','放大','','切换图片缩放'):ctl('sourcePic','放大','','放大完整原图'))+'</div>'
}
function photoFrame(p,i,crop='',large=false,preview=false){
 const id=p.id+'|'+i,loc=p.imgs[i][0]
 const start=crop==='a'?p.cut:0,portion=crop==='q'?p.cut:1-start
 const tag=preview?'div':'button'
 return '<'+tag+' type="button" class="photoBtn '+(crop?'slice':'')+'" data-pic="'+id+'" '+(preview?'':'data-a="'+(large?'zoomPic':'sourcePic')+'" data-v="'+id+'" title="'+(large?'切换缩放':'放大原图')+'"')+'><span class="pic-layer"><img data-start="'+start+'" data-portion="'+portion+'" alt="'+E(loc)+' · 原图 '+(i+1)+'" src="/api/image/'+p.id+'/'+i+'"></span></'+tag+'>'
}
function pictures(p,from=0,to=p.imgs.length,crop=''){
 return p.imgs.slice(from,to).map((_,j)=>'<figure>'+photoTools(p,j+from)+photoFrame(p,j+from,crop)+'</figure>').join('')
}
function layoutPicture(id){
 const [k,n]=id.split('|'),p=pop.open&&pop.preview?.id===k?pop.preview:current?.parts.find(part=>part.id===k)
 if(!p)return
 const offset=p.turns[n],base=p.baseAngles[n],angle=(base+offset)%360
 for(const el of document.querySelectorAll('[data-pic="'+id+'"]')){
  if(el.classList.contains('pic-tools')){
   el.querySelector('.pic-state').textContent=(p.imgs.length>1?'图 '+(+n+1)+' / '+p.imgs.length+'　':'')+(offset?'已转 '+(offset===270?'−90':offset)+'°':base?'已按 Word 转正':'')
   el.querySelector('[data-a=resetPic]').disabled=!offset
   continue
  }
  const im=el.querySelector('img'),layer=im.parentElement
  if(!im.naturalWidth)continue
  const w=im.naturalWidth,h=im.naturalHeight*Number(im.dataset.portion),odd=angle%180!==0
  el.style.aspectRatio=odd?h+' / '+w:w+' / '+h
  // A narrow strip would become several screens tall when rotated to portrait.
  el.style.maxWidth=odd&&el.classList.contains('slice')?(90*h/w)+'dvh':''
  el.style.marginInline='auto'
  el.dataset.angle=angle
  layer.style.width=(odd?w/h*100:100)+'%'
  layer.style.aspectRatio=w+' / '+h
  layer.style.transform='translate(-50%,-50%) rotate('+angle+'deg)'
  im.style.transform='translateY('+(-100*Number(im.dataset.start))+'%)'
 }
}
document.addEventListener('load',e=>{
 const host=e.target.closest?.('.photoBtn[data-pic]')
 if(host)layoutPicture(host.dataset.pic)
},true)
function openPhoto(id){
 const [k,n]=id.split('|'),p=current.parts.find(r=>r.id===k)
 popup(p.imgs[n][0]+' · 完整原图',photoTools(p,+n,true)+'<div class="zoom-area">'+photoFrame(p,+n,'',true)+'</div>',true)
 pop.scrollTop=0
 layoutPicture(id)
}
async function turnPhoto(id,action){
 const [key,i]=id.split('|'),p=current.parts.find(r=>r.id===key)
 if(!p||p.turnPending)return
 const turn=action==='resetPic'?0:(p.turns[i]+(action==='turnLeft'?270:90))%360
 p.turnPending=true
 try{
  await api('rotation/'+key+'/'+i,{turn})
  p.turns[i]=turn
  layoutPicture(id)
 }finally{p.turnPending=false}
}
function toggleZoom(){
 const area=pop.querySelector('.zoom-area')
 const zoom=area.classList.toggle('zoomed')
 pop.querySelector('.pic-tools [data-a=zoomPic]').textContent=zoom?'适宽':'放大'
 if(!zoom)area.scrollTo(0,0)
}
function revealKey(){return 'study:hide-solutions:'+S.name}
function hideSolutions(split=false){
 try{const saved=localStorage.getItem(revealKey());return saved===null?split:saved==='1'}catch{return split}
}
function toggleSolutions(el){
 try{localStorage.setItem(revealKey(),el.checked?'1':'0')}catch{}
 const box=document.querySelector('.solution')
 if(box)box.open=!el.checked
}
function evidenceLink(k,i){
 const c=card(k)
 return c?B('evidence','['+(i+1)+'] '+E(c.loc)+' · '+E(cut(doc(c.doc).name,20)),'doc','bordered',k,'核对引用 '+(i+1)+' · '+c.loc):''
}
async function showEvidence(k){
 const ticket=seq,rec=await api('card/'+k)
 if(ticket!==seq||!card(k))return
 const p=rec.parts.find(r=>r.id===k)
 if(!p)return
 const imgs=p.imgs.map((_,i)=>photoFrame(p,i,'',false,true)).join('')
 const raw='<div class="evidence-text">'+E(p.body||'暂无转写文字')+'</div>'
 const text=imgs?'<details><summary>'+(p.edited?'查看校正文字':'查看转写文字 · 公式请以原图为准')+'</summary>'+raw+'</details>':raw
 popup('核对原文 · '+p.loc,'<div class="stack"><small>'+E(doc(p.doc).name)+'</small><b>'+E(p.label||p.title)+'</b><section class="proof-scroll">'+imgs+text+'</section>'+B('goEvidence','打开原题','book','primary',p.id)+'</div>')
 pop.classList.add('proof')
 pop.preview=p
 pop.scrollTop=0
}
document.getElementById('popup').addEventListener('close',()=>{if(!pop.open)pop.preview=null})
