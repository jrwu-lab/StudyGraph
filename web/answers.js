'use strict'
// The answer is untrusted text. Markdown HTML is disabled and TeX is processed
// before escapes and emphasis, so e.g. matrix row breaks and subscripts survive.
const formatAnswer=(()=>{
 let md
 function formula(tex,display,source){
  try{
   const html=katex.renderToString(tex.trim(),{
    displayMode:display,throwOnError:true,trust:false,strict:'ignore',maxExpand:500,maxSize:25
   })
   return '<span class="'+(display?'math-panel':'math-in-text')+'">'+html+'</span>'
  }catch{
   return '<code class="math-literal" title="未能排版此公式，保留原文">'+E(source)+'</code>'
  }
 }
 function readMath(s,start){
  const opener=s.slice(start,start+2)
  const close=({'$$':'$$','\\[':'\\]','\\(':'\\)'})[opener]||(s[start]==='$'?'$':null)
  if(!close)return
  const a=start+close.length,display=close==='$$'||close==='\\]'
  for(let i=a;i<s.length;i++){
   if(!display&&s[i]==='\n')break
   if(s.startsWith(close,i)){
    if(close==='$'&&s[i+1]==='$')return
    const tex=s.slice(a,i)
    if(!tex.trim()||(close==='$'&&/\s$/.test(tex)&&/\d/.test(s[i+1]||'')))return
    return {tex,display,end:i+close.length}
   }
   if(s[i]==='\\')i++
  }
 }
 function build(){
  const m=window.markdownit({html:false,breaks:true,linkify:false,typographer:false})
  m.inline.ruler.before('escape','study_math',(state,silent)=>{
   if(!['$','\\'].includes(state.src[state.pos]))return false
   const math=readMath(state.src,state.pos)
   if(!math||math.end>state.posMax)return false
   if(!silent){
    const token=state.push('study_math','',0)
    token.content=math.tex
    token.markup=state.src.slice(state.pos,math.end)
    token.meta={display:math.display}
   }
   state.pos=math.end
   return true
  })
  const rules=m.renderer.rules
  rules.study_math=(tokens,i)=>formula(tokens[i].content,tokens[i].meta.display,tokens[i].markup)
  // Parse multiline display math as a block, including blank lines and rows
  // beginning with '-' which would otherwise be split into a Markdown list.
  m.block.ruler.before('fence','study_display',(state,start,end,silent)=>{
   const a=state.bMarks[start]+state.tShift[start]
   if(!['$$','\\['].includes(state.src.slice(a,a+2)))return false
   const math=readMath(state.src,a)
   if(!math)return false
   let last=start
   while(last<end&&state.eMarks[last]<math.end)last++
   if(last>=end||state.src.slice(math.end,state.eMarks[last]).trim())return false
   if(silent)return true
   const t=state.push('study_math','',0)
   t.content=math.tex;t.meta={display:true};t.markup=state.src.slice(a,math.end)
   t.map=[start,last+1];t.block=true;state.line=last+1
   return true
  },{alt:['paragraph','reference','blockquote','list']})
  rules.image=(tokens,i)=>E(tokens[i].content||'图片')
  rules.link_open=(tokens,i)=>{
   const href=tokens[i].attrGet('href')||''
   return /^https?:\/\//i.test(href)?'<a rel="noopener noreferrer" target="_blank" href="'+E(href)+'">':'<a>'
  }
  rules.table_open=()=>'<div class="answer-table"><table>'
  rules.table_close=()=>'</table></div>'
  const fence=rules.fence
  rules.fence=(tokens,i,...args)=>{
   const t=tokens[i]
   if(/^(math|latex|tex)$/i.test(t.info.trim())){
    const src=t.content.trim(),math=readMath(src,0)
    return formula(math?.end===src.length?math.tex:src,true,src)
   }
   return fence(tokens,i,...args)
  }
  return m
 }
 return text=>{
  try{
   md??=build()
   return md.render(text)
  }catch{return '<div class="answer-source">'+E(text)+'</div>'}
 }
})()

function answerCard(a){
 const label=a.general?'未经资料验证':a.extract?'原文摘录':'依据资料生成 · 请核对引用'
 const [model,variant]=(a.model||'').split(' · ')
 const content=a.extract?'<div class="answer-source">'+E(a.answer)+'</div>':formatAnswer(a.answer)
 const links=(a.refs||[]).map(evidenceLink).join('')
 return '<section class="answer" aria-label="回答"><header class="response-bar"><div class="response-info">'+
 (model?'<b title="'+E(a.model)+'">'+I('ai')+E(model)+'</b>'+(variant?'<small class="response-version">'+E(variant)+'</small>':''):'')+'<small>'+E(label)+'</small></div>'+
 '<div class="response-tools">'+(!a.extract?B('toggleSource','查看原文','','','', '查看模型返回的原始文本'):'')+
 B('copyAnswer','复制','','','','复制原始回答，保留公式与排版标记')+'</div></header>'+
 '<div class="answer-body">'+content+'</div>'+
 (links?'<div class="actions answer-refs">'+links+'</div>':'')+'</section>'
}
function toggleAnswerSource(){
 const target=document.querySelector('.answer-body'),button=document.querySelector('[data-a=toggleSource]')
 if(!target||!button)return
 const raw=target.classList.toggle('answer-source')
 if(raw)target.textContent=answer.answer
 else target.innerHTML=formatAnswer(answer.answer)
 button.textContent=raw?'返回排版':'查看原文'
 button.title=raw?'恢复排版视图':'查看模型返回的原始文本'
 button.setAttribute('aria-label',button.title)
}
async function copyAnswer(){
 try{await navigator.clipboard.writeText(answer.answer);toast('已复制回答，保留原始公式与排版')}
 catch{toast('无法访问剪贴板，请手动选择原文复制')}
}
function revealAnswer(){
 const box=document.querySelector('.answer')
 if(!box)return
 if(!current){
  $('main').scrollTop=0
  $('detail').scrollTop=0
 }else box.scrollIntoView({block:'start',inline:'nearest'})
}
