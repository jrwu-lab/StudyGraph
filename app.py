import os,sys,threading,traceback,shutil,secrets,re
from contextlib import asynccontextmanager
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from core import *
os.chdir(ROOT)
os.environ['TMP']=os.environ['TEMP']=str(ROOT/'tmp')
(ROOT/'tmp').mkdir(exist_ok=True)
from fastapi import FastAPI,HTTPException,Request,Response,UploadFile,File,Form
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from pipeline import image_turns,supported_tag,run_job,register_file,index_text,tags,encode
from retrieval import retrieve,excerpt,focus
import local_llm,study,cloud_models

pool=ThreadPoolExecutor(max_workers=1)
passwords=PasswordHasher()
@asynccontextmanager
async def lifespan(app):
    init()
    cloud_models.init_models()
    with conn() as c:
        for k, in c.execute("select id from docs where state not in ('ready','error')"):
            pool.submit(run_job,k)
    yield
    local_llm.stop()

app=FastAPI(lifespan=lifespan,docs_url=None,redoc_url=None,openapi_url=None)
app.add_middleware(TrustedHostMiddleware,allowed_hosts=['127.0.0.1','localhost','testserver'])
app.mount('/assets',StaticFiles(directory='web'),name='static')
def fail(text,status=400):
    raise HTTPException(status,text)
@app.middleware("http")
async def safe(req:Request,next):
    if req.method!='GET' and req.headers.get('X-StudyGraph')!='1':return Response(status_code=403)
    if req.method!='GET' and req.headers.get('origin') not in (None,'http://'+req.headers.get('host')):return Response(status_code=403)
    if int(req.headers.get('content-length','0'))>420*1024**2:return Response(status_code=413)
    r=await next(req)
    r.headers['Cache-Control']='no-store'
    r.headers['X-Content-Type-Options']='nosniff'
    r.headers['Content-Security-Policy']="default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'; object-src 'none'"
    return r
@app.get('/')
def index():return FileResponse('web/index.html')
@app.get('/health')
def health():return {'service':'StudyGraph','version':'2.5'}
def user(req,optional=False):
    with conn() as c:
        r=c.execute('select u.* from sessions s join users u on s.user=u.id where token=? and expires>?',
            (digest(req.cookies.get('sg','')),time.time())).fetchone()
    if not r and not optional:fail('请先登录你的学习空间',401)
    return r
def me(req):return user(req)['id']
def field(obj,k,n=100):
    x=str(obj.get(k,'')).strip()
    if not x or len(x)>n:fail('请填写完整，长度不超过 '+str(n)+' 个字')
    return x
@app.post('/api/auth/{action}')
def auth(action:str,req:Request,res:Response,data:dict):
    with conn() as c:
        c.execute("delete from sessions where expires<=? or token=?",(time.time(),digest(req.cookies.get('sg',''))))
        if action=='logout':
            res.delete_cookie('sg');return {}
        name=field(data,'name',30)
        pw=data.get('password','')
        if not isinstance(pw,str) or len(pw)<8 or len(pw)>160:fail('密码请使用 8 到 160 个字符')
        old=c.execute('select * from users where name=?',(name,)).fetchone()
        if action=='register':
            if old:fail('此用户名已被使用')
            first=not c.execute('select 1 from users').fetchone()
            if first and os.getenv('STUDY_DATA') is None and not data.get('claim'):fail('首次注册请在本机启动页确认接收已导入的资料')
            who=c.execute('insert into users(name,pw) values(?,?)',(name,passwords.hash(pw))).lastrowid
            if first:c.execute("update docs set owner=? where owner=0",(who,))
        elif action=='login':
            if not old:fail('用户名或密码不正确')
            try:passwords.verify(old['pw'],pw)
            except VerifyMismatchError:fail('用户名或密码不正确')
            who=old['id']
        else:fail('未知操作')
        t=secrets.token_urlsafe(40)
        c.execute('insert into sessions values(?,?,?)',(digest(t),who,time.time()+86400*14))
        res.set_cookie('sg',t,max_age=86400*14,httponly=True,samesite='strict')
    return {'name':name}

def one(c,u,key):
    r=c.execute('select * from cards where id=?',(key,)).fetchone()
    if not r or r['doc'] not in allowed(c,u):fail('此内容不可用',404)
    return dict(r)
def own(c,u,key):
    r=c.execute('select * from docs where id=? and owner=?',(key,u)).fetchone()
    if not r:fail('此资料不可管理',403)
    return r
def cardinfo(r):
    x=dict(r)
    for key in ('imgs','tags','concepts','pair_info'):
        if key in x:x[key]=json.loads(x[key] or '{}')
    context=x.pop('tag_context',None) or x.get('body','')
    if not x['edited']:
        text=x['title']+' '+context
        x['tags']=[t for t in x['tags'] if supported_tag(t,text)]
    x.pop('vec',None)
    return x

@app.get('/api/state')
def state(req:Request):
    person=user(req,True)
    today=date.today().isoformat()
    with conn() as c:
        if not person:return {'first':not bool(c.execute('select id from users').fetchone()),'today':today}
        u=person['id'];docs=visible(u,c);ids=[d['id'] for d in docs]
        for d in docs:
            d['mine']=d.pop('owner')==u;d.pop('sha')
            d['reasons']=json.loads(d['reasons'])
        cards=[cardinfo(r) for r in c.execute(f"""select b.id,b.doc,b.pos,b.title,b.section,b.loc,b.tags,case when instr(b.tags,'"IP"') or instr(b.tags,'"内存"') or instr(b.tags,'"矛盾"') then b.body end tag_context,b.hint,b.quality,b.edited,s.root,s.concepts,s.label,s.pair_info,
        coalesce(p.note,'') note,coalesce(p.wrong,0) wrong,coalesce(p.star,0) star,coalesce(p.due,'') due,coalesce(p.streak,0) streak
        from cards b join docs d on b.doc=d.id left join study_index s on b.id=s.card left join personal p on p.card=b.id and p.user=?
        where b.doc in ({marks(ids)}) order by d.created,b.pos""",(u,*ids))]
        models=cloud_models.settings(c,u)
        tasks=visible_tasks(c,u,ids)
        inv=[dict(r) for r in c.execute("""select i.id,d.name,i.expires,u.name visitor from invites i join docs d on d.id=i.doc
          left join users u on u.id=i.member where d.owner=? order by i.created desc""",(u,))]
    return dict(name=person['name'],models=models,docs=docs,cards=cards,tasks=tasks,today=today,invites=inv)

@app.get('/api/card/{key}')
def read(req:Request,key:str):
    u=me(req)
    with conn() as c:
        d=cardinfo(one(c,u,key))
        d['parts']=[cardinfo(r) for r in study.group_rows(c,d)]
        for part in d['parts']:
            part['baseAngles']=image_turns(part)
            offsets=dict(c.execute('select idx,angle from image_rotation where user=? and card=?',(u,part['id'])))
            part['turns']=[offsets.get(i,0) for i in range(len(part['imgs']))]
            if any(part['baseAngles']):part['cut']=0
        from retrieval import relations,source_card
        d['edges']=relations(d['parts'][0]) if source_card(d['parts'][0]) else []
        d['history']=[dict(r) for r in c.execute('select result,created from history where user=? and card=? order by id desc limit 10',(u,key))]
        return d
@app.post('/api/rotation/{key}/{n}')
def rotation(key:str,n:int,req:Request,data:dict):
    u=me(req)
    turn=data.get('turn')
    if type(turn) is not int or turn not in (0,90,180,270):fail('请选择有效的旋转角度')
    with conn() as c:
        c.execute('begin immediate')
        r=one(c,u,key)
        if not 0<=n<len(json.loads(r['imgs'])):fail('图片不存在',404)
        if turn:c.execute('insert or replace into image_rotation values(?,?,?,?)',(u,key,n,turn))
        else:c.execute('delete from image_rotation where user=? and card=? and idx=?',(u,key,n))
    return {'turn':turn}

@app.get('/api/image/{key}/{n}')
def image(req:Request,key:str,n:int):
    u=me(req)
    with conn() as c:d=cardinfo(one(c,u,key))
    if not 0<=n<len(d['imgs']):fail('图片不存在',404)
    return FileResponse(DATA/d['doc']/d['imgs'][n][1],media_type='image/webp')
@app.get('/api/source/{key}')
def source(req:Request,key:str):
    u=me(req)
    with conn() as c:r=own(c,u,key)
    return FileResponse(DATA/key/('source'+r['ext']),filename=r['name'],media_type='application/octet-stream')
@app.post('/api/import')
def upload(req:Request,file:UploadFile=File(...),subject:str=Form('')):
    u=me(req)
    name=Path(file.filename or '文档').name
    if len(subject)>50 or not name or len(name)>220:fail('文件名或栏目过长')
    if Path(name).suffix.lower() not in ('.pdf','.docx','.txt','.md','.png','.jpg','.jpeg','.bmp','.webp'):fail('暂不支持此格式')
    if not file.size or file.size>400*1024**2:fail('请上传非空且不超过 400 MB 的文件')
    path=DATA/uid()
    try:
        with path.open('wb') as f:shutil.copyfileobj(file.file,f,1024**2)
        k,new=register_file(u,path,name,subject.strip())
        if new:pool.submit(run_job,k)
        return dict(id=k,new=new)
    finally:path.unlink(missing_ok=True)
@app.post('/api/doc/{key}/{action}')
def doc_action(key:str,action:str,req:Request,data:dict):
    u=me(req)
    with conn() as c:
        d=own(c,u,key)
        if action=='classify':c.execute('update docs set subject=? where id=?',(field(data,'subject',50),key))
        elif action=='retry' and d['state']=='error':
            c.execute("update docs set state='queued' where id=?",(key,));c.commit()
            pool.submit(run_job,key)
        elif action=='delete':
            if d['state'] not in ('ready','error'):fail('请等入库结束后再删除')
            c.execute('delete from docs where id=?',(key,));c.commit()
            home=DATA/key
            if home.resolve().parent==DATA.resolve() and home.exists():shutil.rmtree(home)
        else:fail('操作不适用')
    return {}
@app.post('/api/card/{key}/{action}')
def update(key:str,action:str,req:Request,data:dict):
    u=me(req)
    with conn() as c:
        r=one(c,u,key)
        if action=='edit':
            own(c,u,r['doc'])
            title=field(data,'title',140);body=str(data.get('body',''))[:25000]
            labels=list(dict.fromkeys(x.strip()[:32] for x in re.split('[,，、]',str(data.get('tags',''))) if x.strip()))[:14]
            v=index_text(title,labels,body,r['hint'])
            c.execute('update cards set title=?,body=?,tags=?,vec=?,edited=1 where id=?',(title,body,pack(labels),v,key))
            study.rebuild(c,r['doc'])
            return {}
        if action=='concept':
            own(c,u,r['doc'])
            name=field(data,'concept',60)
            choice=field(data,'choice',20)
            part=study.group_rows(c,r)[0]
            if choice not in ('hide','confirm','reset') or name.startswith('@'):fail('请选择考点')
            if choice!='reset' and ('concepts' not in part.keys() or json.loads(part['concepts']).get(name,{}).get('kind') not in ('inferred','confirmed')):fail('考点已变更')
            if choice=='reset':
                c.execute('delete from study_choices where card=? and concept=?',(part['id'],name))
            else:
                c.execute('insert or replace into study_choices values(?,?,?)',(part['id'],name,choice))
            study.rebuild(c,r['doc'])
            return {}
        if action in ('pair','unpair','boundary'):
            c.execute('begin immediate')
            r=one(c,u,key)
            own(c,u,r['doc'])
            group=study.group_rows(c,r)
            if action=='boundary':
                n=data.get('index')
                if group[0]['id']!=key or r['section'] or type(n)!=int or not -1<=n<len(json.loads(r['imgs'])):
                    fail('请选择有效的原图分界')
                if n==-1:
                    c.execute("delete from study_choices where card=? and concept='@boundary'",(key,))
                else:
                    c.execute("insert or replace into study_choices values(?,'@boundary',?)",(key,str(n)))
            else:
                if action=='pair':
                    prev=one(c,u,field(data,'previous'))
                    before=study.group_rows(c,prev)
                    if (prev['doc']!=r['doc'] or before[0]['id']!=prev['id'] or group[0]['id']!=key
                        or before[-1]['pos']+1!=r['pos'] or len(before)+len(group)>12
                        or any(p['section'] or p['hint'] for p in before+group)):
                        fail('只能关联同一资料内相邻的两组原文，合计最多 12 段')
                elif group[0]['id']==key:fail('该片段未匹配前题')
                # A split moves the continuation with its first segment.
                tail=group[[p['id'] for p in group].index(key):]
                for p in tail:
                    mode='split' if action=='unpair' and p['id']==key else 'join'
                    c.execute("insert or replace into study_choices values(?,'@pair',?)",(p['id'],mode))
            study.rebuild(c,r['doc'])
            return {}
        c.execute('insert or ignore into personal(user,card) values(?,?)',(u,key))
        if action=='note':
            c.execute('update personal set note=? where user=? and card=?',(str(data.get('note','')).strip()[:5000],u,key))
        elif action=='star':c.execute('update personal set star=1-star where user=? and card=?',(u,key))
        elif action in ('wrong','ok'):
            streak=c.execute('select streak from personal where user=? and card=?',(u,key)).fetchone()[0]
            wait=[2,4,7,14,30][min(streak,4)] if action=='ok' else 1
            due=(date.today()+timedelta(days=wait)).isoformat()
            c.execute('update personal set wrong=?,due=?,streak=? where user=? and card=?',
             (int(action=='wrong'),due,streak+1 if action=='ok' else 0,u,key))
            c.execute('insert into history(user,card,result,created) values(?,?,?,?)',(u,key,action,time.time()))
            group=[p['id'] for p in study.group_rows(c,r)]
            c.execute(f'update tasks set done=1 where user=? and card in ({marks(group)}) and day<=?',(u,*group,date.today().isoformat()))
        else:fail('未知操作')
    return {}
def visible_tasks(c,u,ids):
    return [dict(r) for r in c.execute(f"""select id,title,day,done,card from tasks where user=?
      and (card is null or card in (select id from cards where doc in ({marks(ids)}))) order by day,rowid""",(u,*ids))]

@app.get('/api/tasks')
def task_state(req:Request):
    person=user(req)
    with conn() as c:
        u=person['id']
        return dict(name=person['name'],today=date.today().isoformat(),tasks=visible_tasks(c,u,allowed(c,u)))

@app.post('/api/task')
def task(req:Request,data:dict):
    u=me(req)
    with conn() as c:
        c.execute('begin immediate')
        k=data.get('id')
        if k:
            if data.get('delete'):c.execute('delete from tasks where id=? and user=?',(k,u))
            elif isinstance(data.get('done'),bool):c.execute('update tasks set done=? where id=? and user=?',(int(data['done']),k,u))
            else:c.execute('update tasks set done=1-done where id=? and user=?',(k,u))
        else:
            title=field(data,'title',160);card=data.get('card') or None
            if card:one(c,u,card)
            try:day=date.fromisoformat(data['day']).isoformat()
            except Exception:fail('请选择日期')
            k=uid()
            c.execute('insert into tasks values(?,?,?,?,0,?)',(k,u,title,day,card))
    return {'id':k}
@app.post('/api/share/{action}')
def share(action:str,req:Request,data:dict):
    u=me(req)
    with conn() as c:
        c.execute('begin immediate')
        if action=='create':
            key=field(data,'doc')
            d=own(c,u,key)
            if d['state']!='ready':fail('请等待资料处理完成')
            token=secrets.token_hex(7).upper()
            c.execute('insert into invites values(?,?,?,?,NULL,?)',(uid(),key,digest(token),time.time()+7*86400,time.time()))
            return {'code':token}
        if action=='join':
            code=digest(field(data,'code').upper())
            row=c.execute('select i.id,d.owner from invites i join docs d on d.id=i.doc where token=? and member is null and expires>?',(code,time.time())).fetchone()
            if not row or row['owner']==u:fail('邀请码无效、已使用或属于你自己')
            c.execute('update invites set member=? where id=?',(u,row['id']))
        elif action=='revoke':
            c.execute('delete from invites where id=? and doc in (select id from docs where owner=?)',(data.get('id'),u))
        else:fail('未知操作')
    return {}
@app.post('/api/search')
def search(req:Request,data:dict):
    u=me(req);q=field(data,'q',300)
    start=time.perf_counter()
    ranked,good=retrieve(u,q,data.get('doc',''))
    hits=[]
    if good:
        seen=set()
        with conn() as c:
            for h in ranked:
                if not h['match'] or h['root'] in seen:continue
                seen.add(h['root'])
                r=one(c,u,h['root'])
                s=c.execute('select label from study_index where card=?',(r['id'],)).fetchone()
                h.update(matched=h['id'],id=r['id'],title=s[0] if s else r['title'],loc=r['loc'])
                hits.append(h)
    return dict(hits=hits,good=good,focus=focus(q),ms=round((time.perf_counter()-start)*1000))
@app.get('/api/models')
def model_status(req:Request):
    u=me(req)
    with conn() as c:return cloud_models.settings(c,u)

@app.post('/api/models/{provider}/{action}')
async def model_action(req:Request,provider:str,action:str):
    from starlette.concurrency import run_in_threadpool
    u=me(req)
    # Parse privately: framework validation errors may otherwise echo invalid input.
    try:data=await req.json()
    except (ValueError,UnicodeError):fail('配置格式不正确。')
    if not isinstance(data,dict):fail('配置格式不正确。')
    return await run_in_threadpool(cloud_models.configure,u,provider,action,data)

@app.post('/api/ask')
def answer(req:Request,data:dict):
    u=me(req);q=field(data,'q',300)
    general=data.get('general') is True
    provider=field(data,'provider',20) if 'provider' in data else 'local'
    cloud=provider!='local'
    refs=[];text=''
    if not general:
        topic=str(data.get('topic','')).strip()[:140]
        ranked,good=retrieve(u,topic or q,data.get('doc',''))
        if not good:return dict(insufficient=True)
        with conn() as c:
            candidates=[h for h in ranked if h['match']]
            if data.get('selected'):
                candidates.sort(key=lambda h:h['root']!=data['selected'])
            first=candidates[0]
            if first.get('direct') and not topic and not cloud:
                r=one(c,u,first['id'])
                if r['body']==first['quote']:
                    return dict(answer=r['body'],refs=[r['id']],insufficient=False,extract=True)
            # A question about one solution should not inherit other variants' requirements.
            compare=any(term in q for term in ('区别','比较','哪些','分别','对比','多个','不同','旁边','批注','一致','几种','各自'))
            count=3 if compare or topic else 1
            keys=[]
            for h in candidates:
                if h['id'] in keys:continue
                group=study.group_rows(c,one(c,u,h['id']))
                keys.extend(r['id'] for r in group if r['id'] not in keys)
                count-=1
                if count<=0:break
            for k in keys[:6]:
                r=one(c,u,k);refs.append(k)
                if cloud and not c.execute('select 1 from docs where id=? and owner=?',(r['doc'],u)).fetchone():
                    fail('共享资料仅可在本机处理。请切换本地模型，或限定到自己的资料。',403)
                note=None if cloud else c.execute('select note from personal where card=? and user=?',(k,u)).fetchone()
                body=excerpt(r['body'],q)
                text+=f"[{len(refs)}] "+r['title']+' '+r['loc']+' '+r['hint']+' '+(note[0][:150] if note else '')+'\n'+body+'\n'
        if not text:return dict(insufficient=True)
    if cloud:
        result=cloud_models.answer(u,provider,q,text,data.get('approval'))
        if result.get('preview'):return result
        reply,label=result['answer'],result['model']
    else:
        label=cloud_models.LOCAL
        try:reply=local_llm.generate(q,text)
        except FileNotFoundError:
            fail('本地生成模型未安装，请按 README 配置 Qwen 和 llama.cpp，或切换云端模型。检索仍可使用。',503)
        except Exception:
            traceback.print_exc()
            fail('本地模型暂未就绪，请稍后重试。原始资料仍可阅读。',503)
    with conn() as c:
        for k in refs:one(c,u,k)
    return dict(answer=reply,model=label,refs=refs,insufficient=not general and '资料不足' in reply[:12])
if __name__=='__main__':
    import uvicorn
    uvicorn.run(app,host='127.0.0.1',port=int(os.environ.get('STUDY_PORT','8797')),access_log=False)
