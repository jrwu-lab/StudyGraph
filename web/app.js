'use strict';
const $=id=>document.getElementById(id),root=$('root'),pop=$('popup');
const E=x=>String(x??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const icons={
graph:'M12 5v5M6 17l5-4m7 4-5-4M15 4a3 3 0 1 1-6 0 3 3 0 1 1 6 0M15 12a3 3 0 1 1-6 0 3 3 0 1 1 6 0M8 19a3 3 0 1 1-6 0 3 3 0 1 1 6 0M22 19a3 3 0 1 1-6 0 3 3 0 1 1 6 0',
book:'M12 6Q6 3 2 5v14q5-2 10 1 5-3 10-1V5q-5-2-10 1v14',folder:'M3 4h7l2 3h9v13H3zM3 10h18',edit:'M4 16 16 4l4 4-12 12-5 1zM13 7l4 4',plus:'M5 12h14M12 5v14',tasks:'M9 5H4v16h16V5h-5M9 3h6v4H9zM8 14l3 3 5-6',
share:'M5 14a3 3 0 1 0 0-6 3 3 0 1 0 0 6M19 8a3 3 0 1 0 0-6 3 3 0 1 0 0 6M19 22a3 3 0 1 0 0-6 3 3 0 1 0 0 6M8 10l8-4M8 13l8 5',
star:'m12 3 3 6 6 1-4.5 5 1 6-5.5-3-5.5 3 1-6L3 10l6-1Z',wrong:'M5 3h14v18l-7-4-7 4zM9 7l6 6M15 7l-6 6',
search:'M17 10a7 7 0 1 1-14 0 7 7 0 1 1 14 0m-2 5 6 6',upload:'M12 16V3m-5 5 5-5 5 5M4 15v6h16v-6',
menu:'M4 5h16M4 12h16M4 19h16',logout:'M11 3H4v18h7M9 12h12m-5-5 5 5-5 5',
list:'M9 6h12M9 12h12M9 18h12M3 6h1M3 12h1M3 18h1',close:'M6 6l12 12M18 6 6 18',
back:'M20 12H4m7-7-7 7 7 7',next:'M8 5l7 7-7 7',check:'m4 12 5 5 11-11',ai:'m10 3 2.4 6.6L19 12l-6.6 2.4L10 21l-2.4-6.6L1 12l6.6-2.4ZM19 2v6m-3-3h6',doc:'M5 3h9l5 5v13H5zM14 3v6h5M9 13h6M9 17h6',rotate:'M20 10a8.2 8.2 0 1 0-2 8M20 4v6h-6',pen:'M4 4h16v16H4zM8 9h8M8 14h5',pin:'M12 21c-3-4-7-8-7-12a7 7 0 1 1 14 0c0 4-4 8-7 12M15 9a3 3 0 1 1-6 0 3 3 0 1 1 6 0',lock:'M5 10h14v11H5zM8 10V6a4 4 0 0 1 8 0v4M12 14v3',
trash:'M4 6h16M7 6l1 15h8l1-15M9 6V3h6v3'
};
const I=(icon,cls='')=>icon?'<svg aria-hidden="true" viewBox="0 0 24 24" class="ico '+cls+'"><path d="'+icons[icon]+'"/></svg>':'';
const B=(act,txt,icon='',cls='',val='',alt='')=>'<button type="button" class="'+cls+'" data-a="'+act+'" data-v="'+E(val)+'"'+(alt?' title="'+E(alt)+'" aria-label="'+E(alt)+'"':'')+'>'+I(icon)+txt+'</button>';
const tag=(s,cls='')=>'<span class="badge '+cls+'">'+E(s)+'</span>';
const brand='<div class="brand"><img src="/assets/logo.svg" alt="">研知 <span>StudyGraph</span></div>';
const cut=(s,n=22)=>s?.length>n?s.slice(0,n)+'…':s||'';
const subjects=['考研数学','计算机 408','考研政治','考研英语','待分类'];
const uniq=a=>[...new Set(a.filter(Boolean))];
let S={},page='graph',scope='',topic='',searchResult=null,mode='graph',current=null,answer=null,authMode='',today,menu=false,queued=false,timer,seq=0;
const doc=id=>S.docs.find(d=>d.id===id),card=id=>S.cards.find(c=>c.id===id);
const subject=d=>d.subject||d.suggested||'待分类';
const empty=(msg,link='')=>'<div class="empty">'+I('book')+'<p>'+E(msg)+'</p>'+link+'</div>';
function toast(s){if(pop.open){let err=pop.querySelector('.err');if(err){err.textContent=s;return}}$('toast').textContent=s;$('toast').classList.add('on');clearTimeout(timer);timer=setTimeout(()=>$('toast').classList.remove('on'),3100)}
function popup(title,body,wide=false){clearAnchor();pop.className=wide?'photo':'';pop.innerHTML='<div class="between"><h2>'+E(title)+'</h2>'+B('close','','close','tiny','','关闭')+'</div><div style="height:16px"></div>'+body+'<div class="err" aria-live="polite"></div>';if(!pop.open)pop.showModal()}
const actions=(label,extra='')=>'<div class="actions">'+extra+'<button class="primary" type="submit">'+E(label)+'</button></div>';
async function api(path,data=null){
 let r=await fetch('/api/'+path,data===null?{}:{method:'POST',headers:{'X-StudyGraph':'1',...(data instanceof FormData?{}:{'Content-Type':'application/json'})},body:data instanceof FormData?data:JSON.stringify(data)});
 let x=await r.json().catch(()=>({}));if(!r.ok){if(r.status===401)location.reload();throw Error(typeof x.detail==='string'?x.detail:'处理失败，请检查输入或重试')}return x
}
function art(){
 const nodes=[[205,137,'知识点',50],[80,50,'原题',30],[342,38,'笔记',28],[356,213,'解法',35],[60,222,'错题',26],[225,270,'复习',24]];
 return '<svg class="art" viewBox="0 0 420 308" aria-hidden="true"><g stroke="#bac4ff" stroke-opacity=".44" fill="none"><ellipse cx="210" cy="144" rx="193" ry="105" transform="rotate(-19 210 144)" stroke-dasharray="3 6"/><ellipse cx="210" cy="144" rx="181" ry="114" transform="rotate(26 210 144)" stroke-dasharray="3 6"/>'+nodes.slice(1).map(([x,y])=>'<path d="M205 137L'+x+' '+y+'"/>').join('')+'</g>'+nodes.map(([x,y,t,r],i)=>'<g transform="translate('+x+' '+y+')"><circle r="'+(r+9)+'" fill="#ced4ff" opacity=".09"/><circle r="'+r+'" fill="'+['#eef0ff','#91ead0','#fbd89c','#97e4f3','#ffc6d9','#ded5ff'][i]+'"/><text dy=".35em" text-anchor="middle" font-size="'+(i?13:19)+'" font-weight="600" fill="#272e6b">'+t+'</text></g>').join('')+'</svg>'
}
function auth(){
 let reg=S.first||authMode==='register';
 root.innerHTML='<div class="welcome"><div class="auth"><div class="intro">'+brand+'<h1>从一道题，串起一张知识网。</h1><p>连接你的笔记、原题与每一次复习。</p>'+art()+'<small>'+I('lock')+'　本机检索 · 可选云端模型，发送前由你确认</small></div><div class="authform"><h1>'+(S.first?'创建你的学习空间':reg?'注册新账号':'欢迎回来')+'</h1><p class="muted">'+(S.first?'首次创建的账号将接收本机预备的学习资料。':reg?'独立的学习记录，私有的个人笔记。':'登录研知，继续探索你的知识网络。')+'</p><form class="stack" id="account"><label>用户名<input name="name" minlength="1" maxlength="30" placeholder="输入用户名" autocomplete="username" required></label><label>密码<input name="password" type="password" minlength="8" maxlength="160" placeholder="至少 8 个字符" autocomplete="'+(reg?'new':'current')+'-password" required></label>'+(reg?'<label>确认密码<input type="password" name="repeat" placeholder="再次输入密码" required autocomplete="new-password"></label>':'')+'<p class="err" id="loginerr"></p><button class="primary big">'+(reg?'创建并进入学习空间':'登录学习空间')+I('next')+'</button></form><div class="muted">'+(S.first?'请妥善保存密码。当前版本只支持本机账号。':(reg?'已有账号？':'初次使用？')+B('switch',reg?'返回登录':'创建账号','','link'))+'</div></div></div></div>'
}
const pages={graph:['学习工作台','graph'],docs:['我的资料','folder'],review:['待校对','edit'],wrong:['错题回顾','wrong'],star:['我的收藏','star'],notes:['个人批注','pen'],tasks:['复习计划','tasks'],share:['共享空间','share']};
function needsReview(c){return doc(c.doc).mine&&(c.pair_info?.review||c.quality<.8&&!c.edited)}
function nav(){
 const counts={review:S.cards.filter(needsReview).length,docs:S.docs.length,wrong:S.cards.filter(c=>c.wrong).length,star:S.cards.filter(c=>c.star).length,notes:S.cards.filter(c=>c.note).length};
 const navitems=Object.entries(pages).map(([k,[name,i]])=>B('nav',name+(counts[k]!==undefined?'<small>'+counts[k]+'</small>':''),i,k===page?'active':'',k)).join('');
 return '<aside class="side '+(menu?'open':'')+'">'+brand+'<section class="plan">'+plannerContent()+'</section><div class="nav">'+navitems+'</div><div class="nav"><strong class="muted">学习栏目</strong>'+uniq(S.docs.map(subject)).map((s,i)=>B('column','<i class="dot c'+(i%4)+'"></i><span class="clip">'+E(s)+'</span><small>'+S.docs.filter(d=>subject(d)===s).length+'</small>','','',s)).join('')+'</div><div class="profile row"><span class="avatar">'+E(S.name.slice(0,1))+'</span><div class="fill"><b class="clip">'+E(S.name)+'</b><small>本机私有空间</small></div>'+B('logout','','logout','tiny','','退出登录')+'</div></aside>'
}
function options(){return '<option value="">全部资料</option>'+S.docs.map(d=>'<option value="'+d.id+'" '+(d.id===scope?'selected':'')+'>'+E(d.name)+'</option>').join('')}
function render(){
 if(!S.name)return auth();
 recordPage()
 const top='<header class="top between">'+B('menu','','menu','mobile tiny','','展开导航')+historyControls()+searchBar()+'<div class="row">'+B('upload','<span class="hide-sm">导入资料</span>','upload','primary','','导入资料')+'</div></header>'
 root.innerHTML='<div class="shell">'+nav()+'<div class="content">'+top+'<main id="main"></main></div></div>';
 if(page==='graph')workspace();else screens()
 fillDraft()
}
let column='',readingId='';
function navigate(k){seq++;menu=false;page=k;column='';scope='';topic='';current=null;searchResult=null;answer=null;mode='graph';render()}
async function sync(repaint=true){
 const previous=S.name,version=planRequest,res=await api('state');
 if(previous&&res.name===previous&&version!==planRequest){res.tasks=S.tasks;res.today=today}
 if(previous&&res.name&&previous!==res.name){clearTrail();location.reload();return}
 S=res;today=res.today;
 if(S.cards)indexStudyUnits()
 if(!S.name){clearTrail();seq++;pop.close();authMode='';current=answer=searchResult=null;topic=scope='';page='graph';auth();return}
 if(scope&&!doc(scope)){scope='';topic='';searchResult=answer=null}
 if(searchResult){searchResult.hits=searchResult.hits.filter(h=>card(h.id));if(!searchResult.hits.length)searchResult.good=false}
 if(current&&(!card(current.id)||!card(current.parts[0].id)))current=answer=null
 if(answer?.refs?.some(k=>!card(k)))answer=null;
 if(repaint)render()
}
function topics(cards){
 const m=new Map();for(const c of cards)for(const t of uniq([...c.tags,...Object.keys(c.concepts||{})]))m.set(t,(m.get(t)||0)+1);
 return [...m.keys()].sort((a,b)=>m.get(b)-m.get(a))
}
function results(){
 const available=S.cards.filter(c=>(!scope||c.doc===scope)&&(!c.root||c.root===c.id))
 if(searchResult){const best=searchResult.hits.filter(h=>h.match);return (searchResult.good&&best.length?best:[]).map(h=>card(h.id)).filter(Boolean)}
 if(!topic)topic='全部条目'
 if(topic==='全部条目')return available
 const exact=available.filter(c=>c.tags.includes(topic)||c.concepts?.[topic]);
 return exact.length?exact:available.filter(c=>c.title.includes(topic))
}
function link(c,full=false){
 return B('read','<span class="fill"><small class="clip">'+E((c.section?c.section+'　':'')+c.loc)+' · '+E(cut(doc(c.doc).name,full?45:18))+'</small><b>'+E(c.label||c.title)+'</b></span>'+(full?I('next'):''),'','cardlink '+(current?.id===c.id?'current':''),c.id)
}
function toDetail(){if(innerWidth<=770)$('main').scrollTop=0}
function insufficient(){
 return '<div class="evidence"><b>知识库未找到充分依据</b><p>当前范围内的条目不足以回答问题。可以只用当前问题提问，不附带资料。</p>'+B('general',modelAction(true),'ai','link')+'</div>'
}
function screens(){
 const main=$('main');let html='',description='',widget='',title=pages[page][0]
 if(page==='docs'){
  title=column||'我的资料';description='按栏目整理原件，点击进入文档下的所有条目。'
  widget=B('upload','导入资料','upload','primary')
  html='<div class="actions" style="margin-bottom:18px">'+['',...uniq(S.docs.map(subject))].map(s=>B('column',E(s||'全部资料'),'',s===column?'indigo':'bordered',s)).join('')+'</div><div class="grid">'+S.docs.filter(d=>!column||column===subject(d)).map(d=>{
   let ok=d.state==='ready',bad=d.state==='error',reason=d.reasons?.[0]
   return '<div class="panel stack"><div class="between">'+tag(subject(d),'indigo')+tag(d.mine?d.ext.slice(1).toUpperCase():'共享自 '+d.author)+'</div><h3>'+E(d.name)+'</h3>'+(ok?'<span class="muted">'+S.cards.filter(t=>t.doc===d.id&&(!t.root||t.root===t.id)).length+' 个条目 · '+d.progress+' 段原文 · '+new Date(d.created*1000).toLocaleDateString()+' 导入</span>':bad?'<div class="err">'+E(d.err)+'</div>':'<div class="progress"><div class="between"><b>解析与建索引中</b><small>'+d.progress+' / '+(d.total||'…')+'</small></div><div class="bar"><i style="width:'+(100*d.progress/(d.total||1))+'%"></i></div></div>')+'<div class="muted">系统建议　'+E(d.suggested||'分析中')+(reason?'<br>命中 '+E(reason.hits.slice(0,5).join('、')||'文件名'):'')+'</div><div class="actions">'+B('openDoc','查看条目','book','indigo',d.id)+(d.mine?B('classify','归类','folder','bordered',d.id)+(ok?B('invite','分享','share','bordered',d.id):bad?B('retry','重试','rotate','bordered',d.id):'')+'<a class="link" href="/api/source/'+d.id+'">原件</a>'+((ok||bad)?B('deleteDoc','','trash','danger tiny',d.id,'删除资料'):''):'')+'</div></div>'
  }).join('')+'</div>'+(!S.docs.length?empty('还没有学习资料。支持上传 PDF、Word、图片和文本。'):'')
 }else if(page==='tasks'){
  widget=B('newtask','添加任务','plus','primary');description='按日期安排学习，记录掌握情况会更新下一次复习时间。'
  let days=dayGroups()
  let rec=S.cards.filter(c=>c.due?c.due<=today:c.wrong).sort((a,b)=>a.due.localeCompare(b.due))
  rec=uniq([...rec,...S.cards.filter(c=>c.star&&!c.due),...S.cards.filter(c=>c.hint&&!c.due)]).filter(c=>!S.tasks.find(t=>t.card===c.id&&t.day===today)).slice(0,6)
  html='<div class="grid"><div class="panel stack" style="align-content:start">'+days.map(({label,entries})=>'<h3>'+E(label)+'</h3>'+(entries.map(t=>taskrow(t)).join('')||'<p class="muted">今天还没有安排。</p>')).join('')+'</div><div class="panel stack" style="align-content:start"><h3>'+I('ai')+' 推荐复习</h3>'+ (rec.map(c=>'<div class="stack"><span class="muted">'+(c.due&&c.due<=today?'已到复习时间':c.wrong?'最近标记为错题':c.star?'已收藏，尚未复习':'含核对笔记，适合作为起点')+'</span>'+link(c)+B('addToday','加入今日计划','plus','link',c.id)+'</div>').join('')||'<p class="muted">没有待处理的建议。收藏题目或记录错题后会更新。</p>')+'</div></div>'
 }else if(page==='share'){
  description='在同一服务上的账号间分享资料。每个邀请码限一人，授权从创建起有效 7 天，随时可撤销。'
  widget=B('join','输入邀请码','plus','primary')
  html='<div class="grid"><div class="panel stack" style="align-content:start"><h3>分享给同学</h3><p class="muted">包含该文件全部条目、原图、转写与校正内容。私人批注和学习记录仅自己可见。</p>'+ (S.docs.filter(d=>d.mine&&d.state==='ready').map(d=>'<div class="between"><span class="clip">'+E(d.name)+'</span>'+B('invite','邀请','share','link',d.id)+'</div>').join('')||'<p class="muted">导入完成后可分享。</p>')+'<div class="sep"></div><h3>我发出的邀请</h3>'+ (S.invites.map(i=>'<div class="between"><div class="fill"><b class="clip">'+E(i.name)+'</b><small>'+E(i.expires*1000<Date.now()?'已过期':i.visitor||'待加入')+' · '+new Date(i.expires*1000).toLocaleDateString()+' 到期</small></div>'+B('revoke','撤销','','danger',i.id)+'</div>').join('')||'<p class="muted">暂无邀请</p>')+'</div><div class="panel stack" style="align-content:start"><h3>收到的共享</h3>'+(S.docs.filter(d=>!d.mine).map(d=>B('openDoc',E(d.name)+' · '+E(d.author),'book','bordered',d.id)).join('')||'<p class="muted">使用同学的邀请码即可加入。</p>')+'</div></div>'
 }else{
  let arr=S.cards.filter(c=>page==='review'?needsReview(c):page==='notes'?c.note:c[page])
  if(page==='review')arr.sort((a,b)=>Number(!!b.pair_info?.review)-Number(!!a.pair_info?.review))
  description=arr.length+(page==='review'?' 条 · 优先展示题解待核对的条目，其余为识别分低于 0.80 的原文。打开后可在原图下方核对关联或校正文字。':' 条 · 仅你可见')
  html=arr.length?'<div class="grid">'+arr.map(c=>'<div class="panel stack">'+(page==='review'?'<div>'+tag(c.pair_info?.review||'文字待校对',c.pair_info?.review?'amber':'')+'</div>':'')+link(c)+(c.note?'<p class="text">'+E(c.note)+'</p>':'')+(c.due?'<small>下次复习 · '+c.due+'</small>':'')+'<div class="actions">'+B('newtask','加入计划','plus','bordered',c.id)+B('read',page==='review'?'对照原图':'打开原题','book','link',c.id)+'</div></div>').join('')+'</div>':empty('还没有记录。打开条目即可添加。',B('nav','探索知识网络','graph','link','graph'))
 }
 main.innerHTML='<div class="screen"><div class="between"><div><h1>'+E(title)+'</h1><p class="muted">'+E(description)+'</p></div>'+widget+'</div>'+html+'</div>'
}
function promptForm(kind,title,body,label,id=''){popup(title,'<form id="'+kind+'" data-id="'+id+'" class="stack">'+body+actions(label)+'</form>')}
const input=(label,name,value='',attrib='required')=>'<label>'+label+'<input name="'+name+'" value="'+E(value)+'" '+attrib+'></label>'
const colField=(v='',required='')=>'<label>学习栏目<input name="subject" value="'+E(v)+'" list="topics" maxlength="50" placeholder="留空自动推荐，或输入新栏目" '+required+'></label><datalist id="topics">'+uniq([...subjects,...S.docs.map(subject)]).map(t=>'<option value="'+E(t)+'">').join('')+'</datalist>'
async function read(k,fromTask=false){
 const n=++seq, fetched=await api('card/'+k)
 if(!card(k)||!card(fetched.parts[0].id))await sync(false)
 if(n!==seq)return
 if(!current)mode='graph'
 current=fetched;answer=null;
 if(fromTask||page!=='graph'||(scope&&scope!==fetched.doc)||(searchResult&&!resultHit(fetched.parts[0]))){page='graph';mode='graph';scope='';topic='全部条目';searchResult=answer=null}
 render();toDetail()
}
async function runsearch(q,range=scope){
 if(!q){navigate('graph');return}
 const n=++seq
 const r=await api('search',{q,doc:range})
 if(n!==seq)return
 let first=r.hits[0],item=first?await api('card/'+first.id):null
 if(n!==seq)return
 if(first&&!card(first.id))await sync(false)
 if(n!==seq)return
 scope=range;column='';searchResult=r;page='graph';current=item;answer=null;mode='graph';topic=q;render();$('main').scrollTop=0
 if(!r.good||r.hits[0]?.quote)toDetail()
}
async function updateCard(k,a,data={}){
 const y=$('detail')?.scrollTop||0,from=current?.id===k
 const version=seq
 await api('card/'+k+'/'+a,data)
 if(a==='note'&&drafts.get(k)===data.note)drafts.delete(k)
 if(a==='ok'||a==='wrong')notifyPlan()
 if(pop.open)pop.close()
 await sync(false)
 if(version!==seq)return
 const updated=current?await api('card/'+current.id):null
 if(version!==seq)return
 current=updated
 if(searchResult&&['edit','note','concept','unpair','pair','boundary'].includes(a)){
  const found=await api('search',{q:topic,doc:scope})
  if(version!==seq)return
  searchResult=found;answer=null
 }
 render()

 if(from&&$('detail'))$('detail').scrollTop=y
}
async function newTask(title,day,key){
 await changePlan({title,day,card:key})
 pop.close();toast('已添加复习任务 · '+day)
}
async function act(a,v){
 if(a==='toggleSource')return toggleAnswerSource()
 if(a==='copyAnswer')return copyAnswer()
 if(modelActions.has(a))return handleModel(a,v)
 if(a==='fold'){setFold(!folded());repaintPlan();return}
 if(a==='newtask'&&document.querySelector('.side.open'))menu=true
 else{menu=false;document.querySelector('.side')?.classList.remove('open')}
 if(a==='backPage')return history.back()
 if(a==='forwardPage')return history.forward()
 if(a==='taskRead')return read(v,true)
 if(a==='taskJump'){navigate('tasks');const line=$('main').querySelector('[data-row="'+v+'"]');line?.classList.add('jumped');line?.scrollIntoView({block:'center'});return}
 if(a==='switch'){authMode=authMode==='register'?'login':'register';return auth()}
 if(a==='menu'){menu=true;document.querySelector('.side').classList.add('open');return}
 if(a==='close')return pop.close()
 if(a==='logout'){await api('auth/logout',{});location.reload();return}
 if(a==='nav'){const n=++seq;await sync(false);if(n===seq)navigate(v);return}
 if(a==='column'){seq++;column=v;page='docs';scope=topic='';current=answer=searchResult=null;return render()}
 if(a==='read')return read(v)
 if(a==='hub'){if($('detail'))$('detail').scrollTop=0;return toDetail()}
 if(a==='graph'||a==='list'){const y=$('detail').scrollTop,body=$('note')?.elements.note.value;mode=a;render();$('detail').scrollTop=y;if($('note')&&body!==undefined)$('note').elements.note.value=body;return}
 if(a==='localTopic')return runsearch(v,current.doc)
 if(a==='topic')return runsearch(v)
 if(a==='openDoc'){seq++;scope=v;mode='list';topic='全部条目';page='graph';current=answer=searchResult=null;return render()}
 if(a==='star'||a==='wrong'||a==='ok'){await updateCard(v,a);return toast(a==='wrong'?'已记入错题，明天复习':a==='ok'?'已更新掌握记录':'收藏已更新')}
 if(a==='sourcePic')return openPhoto(v)
 if(a==='zoomPic')return toggleZoom()
 if(['turnLeft','turnRight','resetPic'].includes(a))return turnPhoto(v,a)
 if(a==='evidence')return showEvidence(v)
 if(a==='goEvidence'){pop.close();return read(v)}
 if(a==='editPart')return editPart(current.parts.find(p=>p.id===v))
 if(a==='toNote'){$('note').scrollIntoView({block:'center'});$('note').elements.note.focus();return}
 if(a==='approveTag'||a==='hideTag'){
  const k=current.parts[0].id
  await updateCard(k,'concept',{concept:v,choice:a==='approveTag'?'confirm':'hide'})
  if(a==='hideTag'){popup('已移除推断考点','<p>'+E(v)+' 已从该题的推断索引移除。</p>'+B('restoreTag','撤销移除','rotate','link',v))}
  else toast('已确认考点')
  return
 }
 if(a==='restoreTag'){await updateCard(current.parts[0].id,'concept',{concept:v,choice:'reset'});return}
 if(a==='pairCheck'){
  const [left,right]=v.split('|').map(card)
  popup('确认关联题解？','<p>把从 '+E(right.loc)+' 开始的这组原文作为 '+E(left.loc)+' 的解答。共享读者也会看到此关联，个人批注和记录保留在原段。</p>'+B('pairNow','确认关联','','primary',v))
  return
 }
 if(a==='pairNow'){
  const [previous,key]=v.split('|')
  await updateCard(key,'pair',{previous});toast('题目与解答已关联');return
 }
 if(a==='saveBoundary'||a==='resetBoundary'){
  const index=a==='resetBoundary'?-1:Number($('firstAnswer').value)
  await updateCard(current.parts[0].id,'boundary',{index});toast('已更新解答分界');return
 }
 if(a==='detach'){popup('解除关联？','<p>保留原图、文字和学习记录，从这一段开始的内容将分开显示。</p>'+B('splitNow','解除关联','','bordered',v));return}
 if(a==='splitNow'){await updateCard(v,'unpair');toast('已解除关联，保留原始记录');return}
 if(a==='classify')return promptForm('classify','确认学习栏目','<p>'+E(doc(v).name)+'</p><small>推荐栏目 · '+E(doc(v).suggested)+'</small>'+colField(subject(doc(v)),'required'),'保存分类',v)
 if(a==='upload')return promptForm('upload','导入学习资料','<label class="upload">'+I('upload')+'选择一个或多个本地文件<input name="files" id="files" type="file" multiple required accept=".pdf,.docx,.md,.txt,.jpg,.jpeg,.png,.webp,.bmp"></label><small>PDF、DOCX、图片、Markdown 或 TXT，每份最多 400 MB。文件保存在本机，扫描图片会自动进入 OCR 队列。</small>'+colField(column)+'<div id="upstatus" class="muted"></div>','开始导入')
 if(a==='deleteDoc')return promptForm('removeDoc','删除这份资料？','<p>'+E(doc(v).name)+'</p><p class="muted">将删除本机知识库中的副本、索引、相关批注及共享授权，无法恢复。上传前的原始文件不受影响。</p>','确认删除',v)
 if(a==='retry'){await api('doc/'+v+'/retry',{});return sync()}
 if(a==='join')return promptForm('join','加入共享资料',input('邀请码','code'),'加入学习')
 if(a==='invite'){
  const r=await api('share/create',{doc:v})
  popup('邀请码已生成','<div class="stack"><p>'+E(doc(v).name)+'</p><input id="code" style="font-size:22px;letter-spacing:.13em" value="'+r.code+'" readonly><small>单次使用 · 从现在起有效 7 天。此文件的全部条目、原图和校正文字可见，私人批注保持私密。仅限同一部署下的账号使用。</small>'+B('copy','复制邀请码','share','primary')+'</div>')
  return sync()
 }
 if(a==='copy'){let t=$('code');t.select();await navigator.clipboard.writeText(t.value);pop.querySelector('.primary').textContent='已复制';return}
 if(a==='revoke'){await api('share/revoke',{id:v});await sync();return toast('授权已撤销')}
 if(a==='newtask')return promptForm('task','添加复习任务',input('任务内容','title',v?'复习 · '+cut(card(v).label||card(v).title,110):'','maxlength="160" required')+input('复习日期','day',today,'type="date" required'),'加入计划',v)
 if(a==='addToday')return newTask('复习 · '+cut(card(v).label||card(v).title,110),today,v)
 if(a==='removeTask')return changePlan({id:v,delete:true})
 if(a==='ask'||a==='general')return askModel(a==='general')
}
document.addEventListener('click',e=>{
 const b=e.target.closest('button[data-a]');
 if(!b){if(!e.target.closest('.side'))document.querySelector('.side')?.classList.remove('open');return}
 const {a,v}=b.dataset
 b.disabled=true;act(a,v).catch(e=>toast(e.message)).finally(()=>{if(a==='resetPic')layoutPicture(v);else b.disabled=false})
})
document.addEventListener('change',async e=>{
 try{
  if(e.target.id==='hide-solutions')return toggleSolutions(e.target)
  if(e.target.dataset.task){const el=e.target;el.disabled=true;try{await changePlan({id:el.dataset.task,done:el.checked})}catch(err){el.checked=!el.checked;checkPlan();throw err}finally{el.disabled=false}}
  if(e.target.id==='scope'){scope=e.target.value;mode='list';topic='全部条目';page='graph';current=answer=searchResult=null;seq++;render()}
 }catch(err){toast(err.message)}
})
document.addEventListener('submit',async e=>{
 e.preventDefault();const f=e.target,fd=new FormData(f),values=Object.fromEntries(fd),id=f.dataset.id
 const btn=e.submitter;if(btn)btn.disabled=true
 try{
  switch(f.id){
   case 'modelKey':await saveModel(f,values);break
   case 'account':{
    let reg=S.first||authMode==='register'
    if(reg&&values.repeat!==values.password)throw Error('两次密码输入不一致')
    await api('auth/'+(reg?'register':'login'),{name:values.name,password:values.password,claim:S.first})
    await sync();if(!S.docs.length)navigate('docs');break
   }
   case 'search':await runsearch($('query').value.trim());break
   case 'upload':{
    const files=fd.getAll('files');let count=0
    for(let file of files){
     const body=new FormData();body.append('file',file);body.append('subject',values.subject)
     if($('upstatus'))$('upstatus').textContent='正在导入 '+file.name
     const x=await api('import',body);if(x.new)count++
    }
    pop.close();await sync(false);navigate('docs');toast('新导入 '+count+' 份，跳过重复文件 '+(files.length-count)+' 份');break
   }
   case 'classify':await api('doc/'+id+'/classify',values);pop.close();column='';await sync();toast('学习栏目已更新');break
   case 'removeDoc':await api('doc/'+id+'/delete',{});pop.close();await sync();toast('已删除该资料');break
   case 'correct':await updateCard(id,'edit',values);toast('已重建该条索引');break
   case 'note':await updateCard(current.id,'note',values);toast('私人批注已保存');break
   case 'join':await api('share/join',values);pop.close();await sync(false);navigate('share');toast('已加入共享学习');break
   case 'task':await newTask(values.title,values.day,id);break
  }
 }catch(err){if($('loginerr'))$('loginerr').textContent=err.message;else toast(err.message)}
 finally{if(btn)btn.disabled=false}
})
document.addEventListener('keydown',e=>{if(e.key==='Escape'){document.querySelector('.side')?.classList.remove('open')}if((e.ctrlKey||e.metaKey)&&e.key==='k'&&$('query')){e.preventDefault();$('query').select()}})
setInterval(async()=>{
 if(!S.name||pop.open||document.hidden)return
 if(!['INPUT','TEXTAREA','SELECT'].includes(document.activeElement.tagName)&&page==='docs'&&S.docs.some(d=>!['ready','error'].includes(d.state))){
 const scroll=$('main').scrollTop;await sync();$('main').scrollTop=scroll
 }
 if(S.docs.some(d=>!d.mine)){
   const newS=await api('state')
   if(S.docs.some(d=>!d.mine&&!newS.docs.find(n=>n.id===d.id))){S=newS;indexStudyUnits();navigate('share');toast('部分共享权限已到期或被撤销')}
 }
},4500)
sync().catch(e=>{root.textContent='无法连接本机服务，请重新启动研知。'+e.message})
