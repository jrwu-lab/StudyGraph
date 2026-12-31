'use strict'
// Keep the task panel independent of the reader, its scroll position and note draft.
const planChannel=typeof BroadcastChannel==='function'?new BroadcastChannel('studygraph-tasks'):null
let planRequest=0,planChanges=Promise.resolve(),pendingTasks=0
function foldKey(){return 'sg:plan:'+S.name}
function folded(){try{return localStorage.getItem(foldKey())==='closed'}catch{return false}}
function setFold(closed){try{localStorage.setItem(foldKey(),closed?'closed':'open')}catch{}}
function dayGroups(){
 const groups=new Map([[today,[]]])
 for(const t of S.tasks){
  if(!groups.has(t.day))groups.set(t.day,[])
  groups.get(t.day).push(t)
 }
 const order=['今天','逾期','计划','历史']
 return [...groups].map(([day,entries])=>{
  const phase=day===today?0:day>today?2:entries.some(t=>!t.done)?1:3
  return {day,entries,phase,label:order[phase]+' · '+day}
 }).sort((a,b)=>a.phase-b.phase||(a.phase===3?-1:1)*a.day.localeCompare(b.day))
}
function taskrow(t,mini=false){
 const label='<span class="task-name">'+E(t.title)+'</span>'
 const name=t.card?B('taskRead',label,'','fill '+(t.done?'done':''),t.card,t.title):mini?B('taskJump',label,'','fill '+(t.done?'done':''),t.id,t.title):'<span class="fill task-name '+(t.done?'done':'')+'">'+E(t.title)+'</span>'
 return '<div class="row task-row" data-row="'+t.id+'"><input type="checkbox" aria-label="'+E(t.title)+'" data-task="'+t.id+'" '+(t.done?'checked':'')+'>'+name+(mini?'':B('removeTask','','trash','tiny danger',t.id,'删除任务'))+'</div>'
}
function plannerContent(){
 const n=S.tasks.length,done=S.tasks.filter(t=>t.done).length
 const closed=folded(),days=dayGroups()
 const body=days.map(({label,entries})=>{
  if(!entries.length)return ''
  return '<div class="mini-day"><small>'+E(label)+'</small>'+entries.map(t=>taskrow(t,true)).join('')+'</div>'
 }).join('')
 return '<div class="between"><button type="button" class="plan-toggle" data-a="fold" aria-expanded="'+(!closed)+'" aria-controls="plan-body">'+I('next')+'<strong>复习任务</strong><small aria-live="polite">'+done+' / '+n+'</small></button>'+B('newtask','','plus','tiny','','添加任务')+'</div>'+
 '<div id="plan-body" '+(closed?'hidden':'')+'><div class="bar" title="全部任务完成进度"><i style="width:'+(n?done/n*100:0)+'%"></i></div><div class="mini-scroll">'+(body||B('newtask','安排今天的复习','plus','mini'))+'</div>'+B('nav','计划与建议 ↗','','link','tasks')+'</div>'
}
function repaintPlan(reveal=''){
 const el=document.querySelector('.side .plan')
 if(!el)return
 const prev=el.querySelector('.mini-scroll')?.scrollTop||0
 el.innerHTML=plannerContent()
 const list=el.querySelector('.mini-scroll')
 list.scrollTop=prev
 const row=reveal&&list.querySelector('[data-row="'+reveal+'"]')
 if(row)row.scrollIntoView({block:'nearest'})
 if(page==='tasks'){
  const main=$('main'),scroll=main.scrollTop
  screens();main.scrollTop=scroll
  if(reveal)main.querySelector('[data-row="'+reveal+'"]')?.scrollIntoView({block:'nearest'})
 }
}
function notifyPlan(){planChannel?.postMessage('refresh')}
async function refreshPlan(reveal='',force=false){
 if(!S.name||(!force&&(document.hidden||pendingTasks)))return
 const ticket=++planRequest,owner=S.name
 const state=await api('tasks')
 if(ticket!==planRequest||owner!==S.name)return
 if(state.name!==S.name){location.reload();return}
 if(state.tasks.some(t=>t.card&&!card(t.card))){await sync(false);force=true}
 if(ticket!==planRequest||owner!==S.name)return
 if(!force&&today===state.today&&JSON.stringify(S.tasks)===JSON.stringify(state.tasks))return
 today=S.today=state.today;S.tasks=state.tasks
 repaintPlan(reveal)
}
function changePlan(data){
 planRequest++;pendingTasks++
 const next=planChanges.then(async()=>{
  const r=await api('task',data)
  if(!data.id)setFold(false)
  notifyPlan()
  await refreshPlan(data.id?'':r.id,true)
 }).finally(()=>pendingTasks--)
 planChanges=next.catch(()=>{})
 return next
}
function checkPlan(){refreshPlan().catch(()=>{})}
if(planChannel)planChannel.onmessage=checkPlan
document.addEventListener('visibilitychange',checkPlan)
window.addEventListener('focus',checkPlan)
setInterval(checkPlan,6000)
