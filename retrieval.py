"""Space-filtered BM25 + MiniLM with rank fusion. No cross-space corpus statistics."""
from core import *
from encoder import encode
from pipeline import supported_tag
from study import method_key
import numpy as np
from collections import Counter
import re,math,unicodedata
def clean(s):
    return re.sub(r'\s+','',unicodedata.normalize('NFKC',s).lower())
def words(s):
    out=[]
    for x in re.findall('[\u4e00-\u9fff]+|[a-z]+[a-z0-9_]*|[0-9]+',s.lower()):
        if '\u4e00'<=x[0]<='\u9fff':
            out.extend(x[i:i+2] for i in range(len(x)-1) if x[i:i+2] not in STOP)
            if len(x)==1:out.append(x)
        elif len(x)>1:out.append(x)
    return out
STOP=set('请问 什么 怎么 哪个 如何 资料 哪道 题目 对应 为什么 这个 可以 有哪 些题 我的 里的 里面 题的 的是 关于 一下 帮我 解释 根据 这份 代码 中的 是否 找出 计算'.split())

def focus(q):
    x=clean(q).strip('“”「」?？。!！ ')
    x=re.sub(r'^(?:请问|请|帮我|查一下|介绍一下|解释一下|简述|什么是|何为|有哪些关于|资料中|找出|搜索|查询)+','',x)
    x=re.sub(r'(?:是什么|指什么|有哪些|包括哪些(?:内容|部分)?|包含什么|包括什么|包括哪几种|有哪些内容|的定义|的含义|的概念|在哪(?:一页|里)?|是指什么|是什么呢|是什么东西|是什么内容|怎么理解|的内容|有哪些部分|有哪些种类|的构成|由什么组成|有哪几种|分为哪几类|的组成|的分类|及其含义|是啥|是什么样的)[?？。!！]*$','',x)
    return x.strip('“”「」?？。!！ ') or clean(q)

def source_card(row):
    return bool(re.fullmatch(r'(?:知识点|考点|例题|专题|要点|习题) \d+',row['section'] or ''))

def excerpt(body,q,limit=600):
    if len(body)<=limit:return body
    ts=set(words(q))
    key=focus(q)
    cleaned=clean(body)
    if key and key in cleaned:
        pos=cleaned.index(key)
        pos=next((i for i in range(0,len(body)+100,100) if len(clean(body[:i]))>pos),0)
        start=max(0,min(len(body)-limit,pos-limit//2))
    else:
        start=max(range(0,len(body),max(limit//4,1)),key=lambda i:sum(k in body[i:i+limit].lower() for k in ts))
    end=start+limit
    return ('… ' if start else '')+body[start:end]+(' …' if end<len(body) else '')

def relations(row):
    """Only project subheadings and attributes supported by a line in this card."""
    edges=[]
    title=row['title']
    parent=title
    def add(a,r,b,quote):
        if a!=b and 1<len(b)<=16 and len(edges)<10:
            edges.append(dict(start=a,relation=r,end=b,quote=quote))
    for line in row['body'].splitlines():
        m=re.fullmatch(r'([\u4e00-\u9fff]{2,14})[（(]([^（）()]{2,12})[）)]',line)
        if m:
            parent=m[1]
            add(title,'分项',parent,line)
            if not re.search('地位|作用|阶段|时期|简称',m[2]):add(parent,'括注',m[2],line)
            continue
        m=re.fullmatch(r'(.{2,16})的([^：:]{1,8})[：:]([\u4e00-\u9fff]{2,12})[。]?',line)
        if m and m[1] in (title,parent):add(m[1],m[2],m[3],line)
        m=re.search(r'起主导作用的是([\u4e00-\u9fff]{2,15})[。]?$' ,line)
        if m and parent!=title:add(parent,'起主导作用',m[1],line)
    return edges

def supports(q,row):
    # Match the requested attribute as well as its subject. A related chapter
    # does not establish a date, a translation, an author or a measurement.
    text=clean(row['title']+' '+row['body']+' '+row['note']+' '+row['hint'])
    for pattern,evidence in (
        ('发明人|发明者|谁发明','发明'),('英文|英语翻译|英译','[a-z]{4,}'),
        ('几几年|哪一年|哪年|何年','[0-9]{3,4}年?|[〇一二三四五六七八九零]{4}年'),
        ('谁提出|提出者','提出'),('起源|诞生','起源|诞生'),('作者是谁|谁写的','作者|著者|撰写'),
        ('票价|价格是多少|多少钱','元|价格|票价'),('经纬度','经度|纬度|经纬'),
        ('录取分数线','分数线'),('邮政编码|邮编','邮编|邮政编码'),
        ('下载地址|网址','https?://'),('联系电话|电话号码','电话|手机号码')):
        if re.search(pattern,q) and not re.search(evidence,text):return False
    return True

def retrieve(uid,q,scope='',method='hybrid'):
    with conn() as c:
        docs={d['id']:d for d in visible(uid,c) if d['state']=='ready' and (not scope or d['id']==scope)}
        rows=c.execute(f"""select b.*,s.root,s.label,s.concepts,coalesce(p.note,'') note from cards b left join study_index s on s.card=b.id left join personal p on b.id=p.card and p.user=?
        where b.doc in ({marks(docs)}) order by b.doc,b.pos""",(uid,*docs)).fetchall()
    if not rows:return [],False
    key=focus(q)
    loc=re.fullmatch(r'第(\d+)段',key)
    if loc and method=='hybrid':
        hits=[dict(id=r['id'],root=r['root'] or r['id'],title=r['title'],loc=r['loc'],
            source=docs[r['doc']]['name'],reason='原文段号',match=True,window=0,windows=0,
            bm=0,similarity=0,coverage=1) for r in rows
            if '段' in r['loc'] and loc[1] in re.findall(r'\d+',r['loc'])]
        return hits,bool(hits)
    method_name=method_key(q) or method_key(key)
    indexed=[json.loads(r['concepts'] or '{}').get(method_name) for r in rows]
    if not any(indexed) and method_key(key)!=method_name:
        indexed=[json.loads(r['concepts'] or '{}').get(method_key(key)) for r in rows]
    ts=set(words(q))-{'题','的','第'}
    pair=re.fullmatch(r'(.{2,16}?)(?:与|和|跟|及)(.{2,16}?)(?:的|有何|有什么)?(?:关系|联系|区别|不同)',key)
    exclusions=re.findall(r'(?:不需要|无需|不包括|不用输出|排除|不要)([\u4e00-\u9fffA-Za-z_]{2,14})',q)
    scores=[];freq=Counter();has_index=any(indexed)
    for r in rows:
        title=clean(r['title'])
        body=clean(r['body'])
        top=clean(' '.join([r['title'],r['tags'],r['section'],r['note']]))
        derived=clean(r['label'] or '') if method=='hybrid' and r['root']==r['id'] and r['label']!=r['title'] else ''
        if derived:top+='|'+derived
        full=body+'|'+clean(r['hint'])
        bag={t:min(full.count(t),5)+4*min(top.count(t),2) for t in ts if t in top or t in full}
        freq.update(bag.keys())
        level=0
        if len(key)>=2 or key=='秩':
            if key in (title,clean(r['section'])):level=5
            elif key in title or (key in derived and not has_index) or (key in derived and key in body):level=4
            elif key in body:level=3
            elif key in clean(r['note']):level=2
            elif key in top or key in full:level=1
        if pair and all(x in title+'|'+body for x in pair.groups()):level=max(3,level)
        scores.append((bag,len(full)+len(top),level))
    v=encode(q)
    vectors=[np.frombuffer(r['vec'],dtype='float32').reshape(-1,v.size) for r in rows]
    offsets=np.cumsum([0]+[len(a) for a in vectors])
    sim=np.concatenate(vectors)@v
    sem=np.maximum.reduceat(sim,offsets[:-1])
    avg=max(1,sum(n for _,n,_ in scores)/len(rows))
    def bm(b,n):
        return sum(math.log(1+(len(rows)-freq[t]+.5)/(freq[t]+.5))*val*2.2/(val+1.2*(.3+.7*n/avg)) for t,val in b.items())
    lex=np.array([bm(b,n) for b,n,_ in scores])
    rr=lambda x:1/(14+np.argsort(np.argsort(-x,kind='stable')))
    bonus=[0,.09,.11,.15,.18,.32]
    result=rr(lex)*(lex>0)+rr(sem)+np.array([bonus[level] for _,_,level in scores])
    if exclusions:
        result-=np.array([.05*any(clean(x) in clean(r['title']) for x in exclusions) for r in rows])
    # Preserve the original scoring paths for benchmark baselines.
    if method=='hybrid':
        def weight(r,x):
            if not x:return 0.
            if x['kind']=='explicit':
                return .15 if method_name in clean(r['body']) else 0.
            if r['id']!=r['root']:return 0.
            # Prefer an exercise about the method over incidental use in another solution.
            return (.25 if x['kind']=='confirmed' else .185)+(.115 if method_name in clean(r['label']) else 0.)
        result+=np.array([weight(r,x) for r,x in zip(rows,indexed)])
    order=np.argsort(-{'bm25':lex,'vector':sem}.get(method,result),kind='stable')
    ranked=[];reliable=False
    lead=rows[order[0]]
    nearby=any(t in q for t in ('旁边','相邻','上题','下题','上一题','下一题','前一段','后一段','批注','一致'))
    has_phrase=any(s[2] for s in scores) or any(indexed)
    for k in order[:10]:
        row=rows[k];b,n,level=scores[k]
        coverage=len(b)/max(len(ts),1)
        accepted=bool(level)
        if not has_phrase and ts:
            accepted=(coverage>=.55 and sem[k]>.37 or coverage>=.25 and len(b)>=3 and sem[k]>.43 or sem[k]>.73 and coverage>=.2)
            if len(b)>=4 and coverage>=.2 and sem[k]>.57:accepted=True
            if len(ts)>=4 and len(b)<2:accepted=False
            if len(key)<=8 and len(b)<2 and coverage<.8:accepted=False
        if not level and source_card(row):
            accepted=accepted and (coverage>=.5 or sem[k]>.71 and coverage>=.4)
        if any(clean(x) in clean(row['title']) for x in exclusions):accepted=False
        neighbor=nearby and bool(ranked and ranked[0]['match']) and row['doc']==lead['doc'] and abs(row['pos']-lead['pos'])==1 and len(b)>=2 and sem[k]>.43
        if neighbor:accepted=True
        if indexed[k] and not exclusions:accepted=True
        term={'ip':'IP','内存':'内存','矛盾':'矛盾'}.get(key.lower())
        if term and not (supported_tag(term,row['title']+' '+row['body']) or
                (row['edited'] and term in json.loads(row['tags'])) or key.lower() in clean(row['note'])):
            accepted=False
        if accepted and not supports(q,row):accepted=False
        if len(ranked)<2 and accepted:reliable=True
        win=int(np.argmax(sim[offsets[k]:offsets[k+1]]))
        reason=['词项与语义','标签或核对提示','私人批注','正文原词','标题包含','标题或编号精确匹配'][level]
        if neighbor:reason='相邻上下文与词项命中'
        h=dict(id=row['id'],title=row['title'],loc=row['loc'],source=docs[row['doc']]['name'],
               bm=round(float(lex[k]),2),similarity=round(float(sem[k]),3),match=bool(accepted),reason=reason,
               window=win,windows=len(vectors[k])-1,coverage=round(coverage,2))
        if accepted and (level>=3 or (not level and source_card(row))) and row['body']:
            if pair and level==3:h['reason']='双概念共现'
            h['framed']=source_card(row)
            if h['framed']:h['edges']=relations(row)
            h['quote']=excerpt(row['body'],q,650 if source_card(row) else 270)
            h['direct']=source_card(row) and ' · OCR】' not in row['body'] and len(row['body'])<=650
        h['root']=row['root'] or row['id']
        if indexed[k]:
            h['method']=indexed[k]
            h['reason']={'explicit':indexed[k]['why'],'inferred':'推断考点','confirmed':'已确认考点'}[indexed[k]['kind']]
        if ' · OCR】' in row['body'] and not source_card(row):h.pop('quote',None)
        ranked.append(h)
    if nearby and method=='hybrid':
        ranked[1:]=sorted(ranked[1:],key=lambda h:not h['reason'].startswith('相邻上下文'))
    if any(x in q for x in ('实测','耗时','多少毫秒','运行时间','跑分')) and not any(
        re.search(r'实测|耗时|毫秒|\d+\s*(?:ms|秒)',rows[k]['body']) for k in order[:3]):
        reliable=False
    return ranked,bool(reliable)
