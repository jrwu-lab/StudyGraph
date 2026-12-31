'use strict'
const modelActions=new Set(['models','modelSelect','modelSetup','modelRemove','confirmRemove','askDirect','approveCloud'])
const vendorHelp={
 deepseek:['DeepSeek 开放平台','https://platform.deepseek.com/api_keys','使用 DeepSeek 开放平台的 API Key。'],
 qwen:['阿里云百炼','https://bailian.console.aliyun.com/','使用中国内地（北京）地域的百炼 API Key。'],
 doubao:['火山方舟','https://console.volcengine.com/ark/region:ark+cn-beijing/apiKey','使用北京地域的方舟 API Key。可将模型 ID 替换为已开通的 ep- 接入点。']
}
function modelBy(id){return S.models.items.find(x=>x.id===id)}
function activeModel(){return modelBy(S.models.active)||modelBy('local')}
function modelAction(general){
 const m=activeModel()
 if(!general&&m.id==='local'&&current&&resultHit(current.parts[0])?.direct)return '查看原文摘录'
 return general?'向'+m.name+'提问':'依据资料回答 · '+m.name
}
function emblem(m){
 const shapes={
  local:'<path d="M5 5h14v14H5zM9 9h6v6H9zM9 2v3m6-3v3m-6 14v3m6-3v3M2 9h3m-3 6h3m14-6h3m-3 6h3"/>',
  deepseek:'<path d="M3 11q4-6 10-2t8-3q1 11-9 12Q5 18 3 11Zm2 1q4-1 7 2m4-6q0-4 4-5"/>',
  qwen:'<path d="m12 2 9 5v10l-9 5-9-5V7Zm0 0v5l5 3v5l4 2m-18 0 4-2v-5l5-3m-5 8 5 3 5-3m-5 3v4M3 7l4 3m10 0 4-3"/>',
  doubao:'<path d="M4 6q0-3 8-3t8 3v9q0 3-7 3l-5 3v-3q-4 0-4-3Zm5 3v3m6-3v3"/>'
 }
 return '<span aria-hidden="true" class="model-mark '+m.id+(m.ready?'':' inactive')+'"><svg viewBox="0 0 24 24">'+shapes[m.id]+'</svg></span>'
}
function pickerButton(){
 const m=activeModel()
 return B('models',emblem(m)+'<span>'+E(m.name)+'</span><svg viewBox="0 0 16 16" aria-hidden="true"><path d="m4 6 4 4 4-4"/></svg>','','model-picker','','选择回答模型，当前为'+m.name)
}
function searchBar(){
 return '<form id="search" class="search fill"><div class="query-line">'+I('search')+'<input id="query" type="search" aria-label="搜索" maxlength="300" autocomplete="off" placeholder="搜索知识点、题目，或直接提问…" value="'+E(topic==='全部条目'?'':topic)+'"><button class="search-submit" type="submit">检索</button></div><div class="model-line"><select id="scope" aria-label="检索范围">'+options()+'</select><div class="model-slot">'+pickerButton()+'</div>'+B('askDirect','提问','','direct-ask','','仅向当前模型提问，不附带资料')+'</div></form>'
}
function paintModels(data){
 S.models=data
 if(document.querySelector('.model-slot'))document.querySelector('.model-slot').innerHTML=pickerButton()
 // Preserve the query, scroll position, drafts and expanded images.
 for(const a of ['ask','general']){
  const b=document.querySelector('#detail [data-a="'+a+'"]')
  if(b)b.innerHTML=I('ai')+modelAction(a==='general')
 }
}
function showModels(){
 const rows=S.models.items.map(m=>{
  const chosen=m.id===S.models.active
  const status=m.id==='local'?(m.ready?'本机运行':'未安装'):m.ready?'已验证':m.configured?'需重新验证':'未配置'
  const cfg=m.id==='local'?'':B('modelSetup',m.configured?'管理':'配置 API','','model-config',m.id)
  const caption='<span class="model-name"><b>'+E(m.name)+'</b><small>'+E(m.model)+'</small></span>'
  return '<div class="model-row '+(chosen?'chosen':'')+'">'+B(m.ready||m.id==='local'?'modelSelect':'modelSetup',emblem(m)+caption,'','model-choice',m.id)+'<span class="model-state '+(m.ready?'live':'')+'">'+(chosen&&m.ready?I('check')+'当前':status)+'</span>'+cfg+'</div>'
 }).join('')
 popup('选择回答模型','<div class="model-items">'+rows+'</div><p class="model-tip">'+(S.models.items[0].ready?'':'本地生成需安装 Qwen 与 llama.cpp，详见 README。')+'回车检索本机资料。点击「提问」仅使用输入的问题。云端调用前可核对发送内容。</p>')
 pop.className='model-panel'
 alignPicker()
 pop.querySelector('.chosen button')?.focus({preventScroll:true})
}
function alignPicker(){
 const b=document.querySelector('.model-picker').getBoundingClientRect()
 const w=pop.offsetWidth
 pop.style.left=Math.max(8,Math.min(innerWidth-w-8,b.right-w+55))+'px'
 pop.style.top=Math.max(8,Math.min(b.bottom+10,innerHeight-pop.offsetHeight-8))+'px'
}
window.addEventListener('resize',()=>{
 if(pop.open&&pop.classList.contains('model-panel')&&document.querySelector('.model-picker'))alignPicker()
})
function clearAnchor(){
 pop.style.removeProperty('left');pop.style.removeProperty('top')
}
function setupModel(p){
 clearAnchor()
 const m=modelBy(p),[name,url,hint]=vendorHelp[p]
 popup(m.name+' · 模型配置','<form class="stack" id="modelKey" data-id="'+p+'" autocomplete="off"><p class="muted">'+hint+' <a target="_blank" rel="noopener noreferrer" href="'+url+'">前往'+name+' ↗</a></p>'+
 '<label>API Key<input type="password" name="key" maxlength="512" minlength="8" autocomplete="new-password" spellcheck="false" autocapitalize="none" placeholder="'+(m.configured?'已加密保存，留空沿用原密钥':'粘贴服务商提供的 API Key')+'" '+(m.configured?'':'required')+'></label>'+
 '<label>模型 ID'+(p==='doubao'?' 或接入点 ID':'')+'<input name="model" autocomplete="off" spellcheck="false" required maxlength="128" value="'+E(m.model)+'"></label>'+
 '<small class="model-tip">密钥经 Windows 加密后按账号保存在本机。验证会向服务商发送一次「只回复 OK」，可能产生少量费用。验证成功后自动切换。</small>'+
 '<div class="between">'+B('models','返回','','bordered')+'<div class="actions">'+(m.configured?B('modelRemove','移除','','danger',p):'')+'<button type="submit" class="primary">验证并使用</button></div></div></form>')
 pop.querySelector('[name=key]').focus()
}
async function saveModel(f,values){
 const p=f.dataset.id
 if(f.dataset.wait)return
 f.dataset.wait='1'
 const submit=f.querySelector('button[type=submit]')
 submit.textContent='正在验证…'
 pop.querySelector('.err').textContent=''
 for(const el of f.elements)el.disabled=true
 const payload={model:values.model.trim(),key:values.key.trim()}
 f.elements.key.value=''
 try{
  const data=await api('models/'+p+'/verify',payload)
  paintModels(data)
  if(f.isConnected&&pop.open)pop.close()
  toast('验证通过，已切换至'+activeModel().name)
 }catch(e){
  await refreshModels()
  if(f.isConnected&&pop.open)throw e
 }finally{
  delete f.dataset.wait
  for(const el of f.elements)el.disabled=false
  submit.textContent='验证并使用'
 }
}
async function refreshModels(){
 try{paintModels(await api('models'))}catch{}
}
let pendingCloud=null
async function handleModel(a,v){
 if(a==='models'){clearAnchor();await refreshModels();showModels();return}
 if(a==='modelSetup')return setupModel(v)
 if(a==='modelSelect'){
  const data=await api('models/'+v+'/select',{})
  paintModels(data);pop.close();toast('已切换至'+activeModel().name);return
 }
 if(a==='modelRemove'){
  popup('移除'+modelBy(v).name+' 的 API Key？','<p>仅移除本账号保存的配置，不会注销服务商的密钥。</p><div class="actions">'+B('modelSetup','取消','','bordered',v)+B('confirmRemove','确认移除','','danger',v)+'</div>')
  return
 }
 if(a==='confirmRemove'){
  paintModels(await api('models/'+v+'/remove',{}));showModels();return
 }
 if(a==='askDirect'){
  if(answer?.busy)return toast('上一条提问正在生成中')
  const q=$('query').value.trim()
  if(!q){$('query').focus();toast('请先输入问题');return}
  return askModel(true,q)
 }
 if(a==='approveCloud'){
  const pending=pendingCloud
  pendingCloud=null
  pop.close()
  if(!pending||pending.version!==seq||pending.payload.provider!==activeModel().id)return
  return sendQuestion(pending.payload,pending.direct,pending.version)
 }
}
function askModel(general,direct=''){
 const q=direct||(searchResult?topic:'请解释资料中与“'+topic+'”有关的知识点和解题方法。')
 const payload={q,general,provider:activeModel().id}
 if(!general)Object.assign(payload,{doc:scope,selected:current?.parts[0].id,topic:searchResult?'':topic})
 return sendQuestion(payload,!!direct,++seq)
}
async function sendQuestion(payload,direct,version){
 const cloud=payload.provider!=='local',preview=cloud&&!payload.approval
 const previous=answer
 if(!preview){
  if(direct){
   page='graph';mode='graph';scope=column='';current=null;topic=payload.q
   searchResult={good:false,hits:[],direct:true};answer=null;render()
  }
  answer={busy:'正在等待'+modelBy(payload.provider).name+'回答…'}
  detail();fillDraft()
 }
 try{
  const res=await api('ask',payload)
  if(version!==seq)return
  if(res.preview){
   if(!preview){answer=direct?null:previous;detail();fillDraft()}
   pendingCloud={version,direct,payload:{...payload,approval:res.approval}}
   popup('发送给'+modelBy(payload.provider).name+'？','<div class="stack"><b>'+E(res.model)+'</b><small>'+(payload.general?'仅发送以下问题。':'将发送以下问题和资料摘录，不附带图片或私人批注。')+' 费用由服务商按用量收取。</small><pre class="cloud-preview">'+E(res.content)+'</pre><div class="actions">'+B('close','取消','','bordered')+B('approveCloud','确认发送','','primary')+'</div></div>')
   return
  }
  answer={...res,general:payload.general}
  trail[trailIndex].answer=answer
  detail();fillDraft();revealAnswer()
 }catch(e){
  if(version!==seq)return
  if(cloud)await refreshModels()
  if(version!==seq)return
  if(!preview){answer=direct?{failure:e.message}:previous;detail();fillDraft()}
  throw e
 }
}
document.getElementById('popup').addEventListener('close',()=>{
 if(pop.open)return
 clearAnchor();pendingCloud=null
 if(pop.querySelector('#modelKey,.cloud-preview,.model-items'))pop.replaceChildren()
})
document.getElementById('popup').addEventListener('click',e=>{
 if(e.target===pop&&pop.classList.contains('model-panel')){
  const b=pop.getBoundingClientRect()
  if(e.clientX<b.left||e.clientX>b.right||e.clientY<b.top||e.clientY>b.bottom)pop.close()
 }
})
