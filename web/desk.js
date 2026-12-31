'use strict'
// Navigation may span the library. Links require evidence from this study unit.
const unitTopics=new Map(),topicUnits=new Map()
function indexStudyUnits(){
 unitTopics.clear();topicUnits.clear()
 for(const part of S.cards){
  const id=part.root||part.id
  unitTopics.set(id,uniq([...(unitTopics.get(id)||[]),...Object.keys(part.concepts||{}),...part.tags]))
 }
 for(const c of S.cards){
  if(c.root&&c.root!==c.id)continue
  for(const t of unitTopics.get(c.id)){
   if(!topicUnits.has(t))topicUnits.set(t,[])
   topicUnits.get(t).push(c)
  }
 }
}
function compatibleDocs(a,b){
 if(a.id===b.id)return true
 if(subject(a)!==subject(b)||subject(a)==='待分类')return false
 const known=d=>d.suggested&&d.suggested!=='待分类'
 return !known(a)||!known(b)||a.suggested===b.suggested
}
function relatedUnits(c){
 const topics=unitTopics.get(c.id)||[],source=doc(c.doc),matches=new Map()
 for(const t of topics){
  for(const other of topicUnits.get(t)||[]){
   if((scope&&other.doc!==scope)||other.id===c.id||!compatibleDocs(source,doc(other.doc)))continue
   if(!matches.has(other.id))matches.set(other.id,{other,common:[],score:0})
   const match=matches.get(other.id)
   match.common.push(t)
   const title=other.label||other.title
   match.score+=1+1/topicUnits.get(t).length
   if(title.includes(t))match.score+=title.length<=18 ? .35 : .1
   if(title.startsWith('求')&&title.includes(t))match.score+=.1
   if(/^第.步|^的|^因为|^所以/.test(title))match.score-=.15
  }
 }
 const distance=r=>r.other.doc===c.doc?Math.abs(r.other.pos-c.pos):Infinity
 return [...matches.values()].sort((a,b)=>b.score-a.score||distance(a)-distance(b))
}
function resultHit(c){return searchResult?.hits.find(h=>h.id===(c.root||c.id))}
function resultLink(c,common){
 const reason=Array.isArray(common)?'<span class="reason">共同考点 · '+E(common.join('、'))+'　/　'+E(cut(doc(c.doc).name,18))+'</span>':''
 const info=c.pair_info||{},locs=info.solutions||[]
 const marker=info.orphan?'题干待核对':locs.length?'解答 '+locs[0]+(locs.length>1?' 等 '+locs.length+' 段':''):info.boundary?'含解答':''
 const h=resultHit(c),sel=(current?.parts[0].id===c.id)
 return B('read','<small>'+E([c.section,c.loc,marker].filter(Boolean).join(' · '))+(h?.method?tag(h.method.kind==='inferred'?'推断考点':h.method.kind==='confirmed'?'已确认':'原文命中',h.method.kind==='inferred'?'amber':'green'):'')+'</small><b>'+E(cut(c.label||c.title,42))+'</b>'+reason,'','matchrow '+(sel?'selected':''),c.id)
}
function workspace(){
 let rows=results(),emptyScope=!S.docs.length
 if(current&&!rows.length&&!searchResult)rows=[card(current.parts[0].id)]
 const here=current&&card(current.parts[0].id),related=here?relatedUnits(here):[]
 const browsing=scope&&!searchResult&&mode==='list'
 const inventory=searchResult||browsing
 const label=searchResult?'检索结果':browsing?'文档条目':'同考点条目'
 const links=inventory?rows.map(resultLink).join(''):related.map(r=>resultLink(r.other,r.common)).join('')
 const tip=inventory?'':!related.length?'暂无同科目、同考点的其他条目。':'仅列出同科目中有共同考点的题目与笔记。'
 const guide=here?'<aside class="guide">'+(mode==='graph'?mapHtml():'')+'<section class="matches"><div class="between"><h3>'+label+' <small>'+(inventory?rows.length:related.length)+'</small></h3>'+B(mode==='list'?'graph':'list',mode==='list'?'显示知识网':scope&&!searchResult?'文档列表':'展开列表',mode==='list'?'graph':'list','link')+'</div>'+(tip?'<p class="related-info">'+tip+'</p>':'')+links+'</section></aside>':''
 $('main').innerHTML='<div class="workspace desk '+(!guide?'solo':'')+'"><section id="detail" class="detail"></section>'+guide+'</div>'
 $('query').value=topic==='全部条目'?'':topic
 if(!current&&!searchResult&&rows.length){
  const hot=uniq(rows.flatMap(r=>Object.keys(r.concepts||{}))).filter(x=>rows.some(r=>r.concepts?.[x]?.kind==='inferred'||r.concepts?.[x]?.kind==='confirmed'||r.concepts?.[x]?.why.startsWith('关联'))).slice(0,7)
  $('detail').innerHTML='<div class="home"><h1>'+E(scope?doc(scope).name:'学习工作台')+'</h1><p class="muted">选择条目阅读原图，或按考点、笔记和原文段号搜索。</p><div class="actions">'+uniq([...hot,...topics(rows)]).slice(0,10).map(t=>B('topic',E(t),'','badge indigo',t)).join('')+'</div>'+rows.map(resultLink).join('')+'</div>'
 }else if(!current&&!searchResult&&!rows.length){
  $('detail').innerHTML=empty(emptyScope?'导入你的第一份资料，开始学习。':'暂无可用条目',B('upload','导入资料','upload','primary'))
 }else detail()
 if(here&&mode==='graph')mountMap(document.querySelector('.map'),here,related,current.edges||[])
}
function feedback(){
 if(!answer)return ''
 if(answer.failure)return '<div class="evidence">'+E(answer.failure)+'</div>'
 if(answer.busy)return '<div class="evidence" role="status">'+E(answer.busy)+'</div>'
 if(answer.insufficient)return insufficient()
 return answerCard(answer)
}
function detail(){
 const dest=$('detail')
 if(!dest)return
 if(current){dest.innerHTML=reader();return}
 if(searchResult&&!searchResult.good){
  dest.innerHTML='<div class="home"><h1>'+E(topic)+'</h1>'+(feedback()||(searchResult.direct?'<p class="muted">点击「提问」重新发送。</p>':insufficient()))+'</div>';return
 }
 dest.innerHTML='<div class="home"><h1>'+E(topic)+'</h1>'+feedback()+results().map(resultLink).join('')+'</div>'
}
function fragment(p){
 return p.imgs.length?pictures(p):'<p class="text">'+E(p.body)+'</p>'
}
function textPanel(p,d){
 return '<details class="raw"><summary>'+E(p.loc)+' · '+(p.edited?'校正文字':'识别文字与校对')+'</summary><p class="muted">公式和符号可能识别有误，请对照原图。</p><pre>'+E(p.body||'无识别文字')+'</pre><div class="actions">'+(d.mine?B('editPart','校正此段','edit','link',p.id):tag('只读共享'))+(p.id!==current.id?B('read','查看该段批注与记录','pen','link',p.id):'')+'</div></details>'
}
function sources(parts,d){
 const p=parts[0],paired=parts.length>1,book=/^(知识点|考点|专题|要点) /.test(p.section)
 const info=p.pair_info||{},separate=info.boundary||0
 const split=p.cut>0&&!paired
 const textSplit=!p.imgs.length?p.body.match(/^([\s\S]+?)\n\s*((?:【?解析】?|解答|答案|解法|解[:：])[\s\S]+)$/):null
 const question=paired||split||separate||textSplit
 const first=split?pictures(p,0,1,'q'):separate?pictures(p,0,separate):textSplit?'<p class="text">'+E(textSplit[1])+'</p>':fragment(p)
 const local=split?pictures(p,0,1,'a'):info.inverted?'<small>已按解答中的得分顺序展示，图号沿用原稿。</small>'+pictures(p,2,3)+pictures(p,1,2):separate?pictures(p,separate):textSplit?'<p class="text">'+E(textSplit[2])+'</p>':''
 const rest=local+parts.slice(1).map(t=>(paired&&(local||parts.length>2)?'<small class="part-source">'+E(t.loc)+'</small>':'')+fragment(t)).join('')
 const partNames=parts.slice(local?0:1).map(t=>t.loc).join(' · ')
 const intro=split?'自动分区':info.review==='多图未分区'?'原图连显，分界待核对':''
 const heading=info.orphan?'解答片段 · 题干待核对':question?'题干':book?'知识点原文':p.section?'题目与解答':p.imgs.length?'原始图文':'原文'
 const native=p.body.split('【')[0].trim()
 const typed=p.imgs.length&&!book&&native&&(!p.body.startsWith('【')||p.edited)?'<p class="text">'+E(native)+'</p>':''
 return '<div class="sourceBox"><div class="between"><h3>'+heading+'</h3><small>'+E(p.loc)+'　'+intro+'</small></div>'+typed+first+(book&&p.body&&!p.body.includes(' · OCR】')?'<p class="text printed">'+E(p.body)+'</p>':'')+'</div>'+
 (info.warning?'<p class="pair-warn">'+E(info.warning)+'</p>':'')+
 (rest?'<label class="practice"><input type="checkbox" id="hide-solutions" '+(hideSolutions(split)?'checked':'')+'>先做题，默认收起解答</label><details class="solution" '+(hideSolutions(split)?'':'open')+'><summary>查看解答 <small>'+E(partNames||p.loc)+'</small></summary><div>'+rest+'</div></details>':'')
}
function pairTools(parts,d){
 const p=parts[0],last=parts.at(-1),info=p.pair_info||{}
 if(p.section||p.hint)return ''
 const rows=parts.slice(1).map(t=>'<div class="actions"><span>'+E(t.loc)+' · '+E(t.pair_info?.reason||'关联原文')+'</span>'+(d.mine?B('detach','从此段拆开','','link',t.id):'')+'</div>')
 if(p.imgs.length>1){
  const options=p.imgs.map((_,i)=>'<option value="'+i+'" '+(i===info.boundary?'selected':'')+'>'+(i?'从图 '+(i+1)+' 开始展示解答':'本段所有图片一起展示')+'</option>').join('')
  rows.push('<div class="actions"><small>'+E(p.loc)+' · '+(info.manual?'手动':'自动')+'分图</small>'+(d.mine?'<select id="firstAnswer" aria-label="选择解答起始图片">'+options+'</select>'+B('saveBoundary','保存分图','','bordered')+(info.manual?B('resetBoundary','恢复自动','','link'):''):E(info.boundary?'解答从图 '+(info.boundary+1)+' 开始':'原图连显'))+'</div>')
 }
 if(d.mine){
  for(const before of [true,false]){
   const adj=S.cards.find(t=>t.doc===p.doc&&t.pos===(before?p.pos-1:last.pos+1))
   if(!adj||adj.section||adj.hint)continue
   const root=card(adj.root||adj.id)
   if(!root||root.id===p.id)continue
   const ids=before?[root.id,p.id]:[p.id,root.id]
   rows.push('<div class="pair-neighbor"><small>'+(before?'上一组':'下一组')+' · '+E(adj.loc)+'　'+E(cut(adj.title,40))+'</small><div class="actions">'+B('evidence','查看原文','doc','link',adj.id)+B('pairCheck',before?'关联到上一题':'将下一组作为解答','','bordered',ids.join('|'))+'</div></div>')
  }
 }
 return rows.length?'<details class="raw pair-tools"><summary>核对题解关联</summary>'+rows.join('')+'</details>':''
}
function suggestions(p,d){
 return Object.entries(p.concepts||{}).filter(([,m])=>m.kind!=='explicit').map(([name,m])=>{
 const pending=m.kind==='inferred'
 return '<div class="suggest"><div><b>'+(pending?'推断考点':'已确认考点')+' · '+E(name)+'</b><p>'+E(m.why)+'</p></div>'+(d.mine?'<div class="row">'+(pending?B('approveTag','确认','','bordered',name):'')+B('hideTag','移除','','link',name)+'</div>':'')+'</div>'
 }).join('')
}
function reader(){
 const c=card(current.id),parts=current.parts,p=parts[0],d=doc(c.doc),hist=current.history
 const hit=resultHit(p),rows=searchResult?results():results().filter(r=>r.doc===p.doc),idx=rows.findIndex(r=>r.id===p.id)
 const controls=(idx>=0&&rows.length>1?'<div class="row">'+(idx?B('read','','back','tiny',rows[idx-1].id,'上一条'):'')+'<small>'+(searchResult?'结果 ':'本资料 ')+(idx+1)+' / '+rows.length+'</small>'+(idx+1<rows.length?B('read','','next','tiny',rows[idx+1].id,'下一条'):'')+'</div>':'')
 const ids=unitTopics.get(p.id)||[]
 const title=p.label||p.title
 const attached=parts.filter(t=>t.id!==current.id).map(t=>card(t.id)).filter(t=>t&&(t.note||t.wrong||t.star||t.due))
 const records=attached.map(t=>B('read',E(t.loc)+' · '+E(cut(t.note||(t.wrong?'待重做':t.star?'已收藏':'待复习'),55)),'pen','bordered',t.id)).join('')
 const explanation=hit?'<details class="why"><summary>检索依据 · '+E(hit.reason)+' · '+searchResult.ms+' ms</summary><p>'+E(hit.reason==='原文段号'?'按原始段号定位，关联片段一起展示。':hit.method?.why||'当前可访问资料经关键词、向量与短语排序。')+(hit.reason==='原文段号'?'':' · BM25 '+hit.bm+' · 余弦 '+hit.similarity+' · '+(hit.window?'正文窗口 '+hit.window+' / '+hit.windows:'标题摘要'))+' · '+E(card(hit.matched)?.loc)+'</p>'+B('evidence','核对命中原文','doc','link',hit.matched)+'</details>':''
 const info=parts.some(t=>t.hint)?'<div class="evidence">'+E(parts.map(t=>t.hint).filter(Boolean).join(' '))+'</div>':''
 const notes='<form id="note" class="stack"><div class="between"><h3>'+I('pen')+' 私人批注</h3><small>'+E(c.loc)+' · 仅自己可见</small></div><textarea maxlength="5000" name="note" placeholder="记录思路、公式或易错点…">'+E(c.note)+'</textarea>'+actions('保存批注')+'</form>'
 return '<article class="reader focus"><div class="between"><small class="crumb">'+E([subject(d),d.name,p.section].filter(Boolean).join('　/　'))+'</small>'+controls+'</div><h1>'+E(title)+'</h1><div class="actions labels">'+ids.map(t=>B('localTopic',E(t),'','badge indigo',t)).join('')+'</div>'+
 '<div class="actions tools">'+B('star',c.star?'已收藏':'收藏','star',c.star?'indigo':'bordered',c.id)+B('wrong',c.wrong?'再次做错':'记为错题','wrong','rose',c.id)+B('ok','已掌握','check','green',c.id)+B('newtask','加入计划','plus','bordered',c.id)+B('toNote','写批注','pen','bordered')+(c.due?'<small>下次复习 '+E(c.due)+'</small>':'')+'</div>'+
 (p.id!==c.id?'<small>当前记录属于 '+E(c.loc)+'，下方一起展示关联题目。</small>':'')+sources(parts,d)+pairTools(parts,d)+suggestions(p,d)+info+explanation+
 feedback()+(topic!=='全部条目'&&hit&&!answer?.busy&&!answer?.insufficient?B('ask',modelAction(false),'ai','bordered'):'')+
 '<div>'+parts.map(x=>textPanel(x,d)).join('')+'</div>'+records+notes+
 (hist.length?'<h3>复习轨迹</h3>'+hist.map(h=>'<div class="between">'+tag(h.result==='ok'?'已掌握':'待重做',h.result==='ok'?'green':'rose')+'<small>'+new Date(h.created*1000).toLocaleString()+'</small></div>').join(''):'')+'</article>'
}
function editPart(p){
 promptForm('correct','校正条目',input('标题','title',p.title,'required maxlength="140"')+input('知识点标签，用逗号分隔','tags',p.tags.join('，'),'maxlength="400"')+'<label>识别文字<textarea name="body" rows="12" maxlength="25000">'+E(p.body)+'</textarea></label><small>原图不变，校正后更新向量与考点。已授权成员可查看修改后的文字。</small>','保存并更新索引',p.id)
}
