'use strict'
// Browser history carries only a tab-local token and position. Never put notes or
// document IDs into URLs. Recheck visibility before rebuilding an old view.
const trail=[],drafts=new Map()
let trailIndex=-1,trailToken='',trailOwner='',restoring=false
function clearTrail(){
 trail.length=0;drafts.clear();trailIndex=-1;trailOwner=S.name
 trailToken=Math.random().toString(36).slice(2)
}
function historyControls(){
 const button=(name,icon,label,disabled)=>'<button type="button" data-a="'+name+'" title="'+label+'" aria-label="'+label+'" '+(disabled?'disabled':'')+'>'+I(icon)+(name==='backPage'?'<span>返回</span>':'')+'</button>'
 return '<nav class="history-controls" aria-label="浏览历史">'+button('backPage','back','返回上一步',trailIndex<1)+button('forwardPage','next','前进',trailIndex>=trail.length-1)+'</nav>'
}
const scrollHosts=['#main','#detail','.guide','.matches','.side','.mini-scroll']
function rememberPosition(){
 const entry=trail[trailIndex]
 if(!entry||!$('main'))return
 entry.scroll=scrollHosts.map(sel=>document.querySelector(sel)?.scrollTop||0)
 entry.panels=Array.from(document.querySelectorAll('#detail details'),el=>el.open)
 entry.map=document.querySelector('.map')?.saveLayout?.()
}
function recordPage(){
 if(restoring)return
 if(trailOwner!==S.name)clearTrail()
 const id=current?.id||'',q=searchResult?topic:''
 const direct=!!searchResult?.direct
 const key=JSON.stringify([page,column,scope,q,id,id?mode:'',direct])
 const previous=trail[trailIndex]
 const view={key,page,column,scope,q,id,mode,direct}
 if(previous?.key===key){Object.assign(previous,view,{answer:answer?.busy?null:answer});return}
 rememberPosition()
 trail.splice(++trailIndex)
 trail.push(view)
 const state={study:trailToken,index:trailIndex}
 if(!trailIndex)history.replaceState(state,'')
 else history.pushState(state,'')
}
function fillDraft(){
 if(current&&$('note')&&drafts.has(current.id))$('note').elements.note.value=drafts.get(current.id)
}
document.addEventListener('input',e=>{
 if(e.target.form?.id==='note'&&current){
  if(e.target.value===card(current.id)?.note)drafts.delete(current.id)
  else drafts.set(current.id,e.target.value)
 }
})
function restorePosition(entry){
 const root=$('main')
 document.querySelectorAll('#detail details').forEach((el,i)=>{if(entry.panels?.[i]!==undefined)el.open=entry.panels[i]})
 const apply=()=>{
  if(root!==$('main')||trail[trailIndex]!==entry)return
  scrollHosts.forEach((sel,i)=>{const el=document.querySelector(sel);if(el)el.scrollTop=entry.scroll?.[i]||0})
  if(entry.map)document.querySelector('.map')?.loadLayout?.(entry.map)
 }
 apply()
 const ready=Array.from(root.querySelectorAll('.photoBtn img'),im=>new Promise(resolve=>{
  if(im.complete){layoutPicture(im.closest('.photoBtn').dataset.pic);resolve();return}
  im.addEventListener('load',resolve,{once:true});im.addEventListener('error',resolve,{once:true})
 }))
 Promise.all(ready).then(()=>requestAnimationFrame(apply))
}
async function revisit(index){
 const entry=trail[index]
 if(!entry||!S.name||trailOwner!==S.name)return
 const n=++seq
 if(pop.open)pop.close()
 rememberPosition()
 let item=null,hits=null,missing=false
 try{
  await sync(false)
  if(n!==seq||trailOwner!==S.name)return
  if((entry.scope&&!doc(entry.scope))||(entry.id&&!card(entry.id)))missing=true
  if(!missing){
   const loaded=await Promise.all([entry.id?api('card/'+entry.id):null,entry.direct?{direct:true,good:false,hits:[]}:entry.q?api('search',{q:entry.q,doc:entry.scope}):null])
   item=loaded[0];hits=loaded[1]
  }
 }catch(err){missing=true}
 if(n!==seq||trailOwner!==S.name)return
 trailIndex=index
 restoring=true
 try{
  menu=false;column=missing?'':entry.column;scope=missing?'':entry.scope
  mode=missing?'graph':entry.mode;topic=missing?'':entry.q||(entry.page==='graph'?'全部条目':'')
  page=missing?'graph':entry.page;current=item;searchResult=hits
  answer=!missing&&entry.answer?.refs?.every(id=>card(id))?entry.answer:null
  render()
  if(missing)toast('该记录暂时不可用，已返回工作台')
  else restorePosition(entry)
 }finally{restoring=false}
}
window.addEventListener('popstate',e=>{
 if(e.state?.study===trailToken&&trail[e.state.index])revisit(e.state.index).catch(err=>toast(err.message))
 else if(S.name){clearTrail();navigate('graph')}
})
window.addEventListener('keydown',e=>{
 if(!S.name||pop.open||!e.altKey||e.ctrlKey||e.metaKey||e.shiftKey)return
 if(e.key==='ArrowLeft'&&trailIndex>0){e.preventDefault();history.back()}
 if(e.key==='ArrowRight'&&trailIndex<trail.length-1){e.preventDefault();history.forward()}
})
