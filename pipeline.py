"""Local extraction and OCR. Domain notes are opt-in by document fingerprint."""
from core import *
from encoder import encode,windows
from layout import pdf_units
from baseline import recommend,xml,norm
from zipfile import ZipFile
from PIL import Image,ImageOps
import io,re,shutil,posixpath,traceback,threading
from collections import Counter
import numpy as np
import pdfplumber
Image.MAX_IMAGE_PIXELS=48_000_000

TERMS="""矩阵 矩阵幂 相似矩阵 行列式 特征值 特征向量 线性代数 线性相关 二次型 置换矩阵 正交矩阵 线性方程组 齐次 线性无关 秩 格林公式 曲线积分 导数 曲面积分 重积分 偏导数 全微分 微分方程 级数 泰勒公式 积分 极限 连续 函数 高等数学 拉格朗日中值定理 概率论 正态分布 条件概率 分布函数 期望 联合分布 相关系数 置信区间 假设检验 方差 随机变量 数学期望 极大似然 微积分 线性变换 数据结构 二叉树 层序遍历 递归 平衡二叉树 链表 快慢指针 单链表 数组 排序 哈希 归并排序 子数组 滑动窗口 双指针 动态规划 无向图 最短路径 最短距离 连通分量 邻接表 邻接矩阵 图论 二分图 迪杰斯特拉 Dijkstra BFS DFS 操作系统 进程 线程 死锁 信号量 内存 分页 计算机网络 TCP IP 流量控制 拥塞控制 计算机组成原理 流水线 马克思主义 唯物辩证法 剩余价值 矛盾 认识论 政治经济学 史纲 阅读理解 长难句 定语从句 英语写作""".split()
OCR=None
def recognize(img):
    global OCR
    if OCR is None:
        from rapidocr_onnxruntime import RapidOCR
        OCR=RapidOCR(intra_op_num_threads=2,inter_op_num_threads=1,det_limit_type='max',det_limit_side_len=1050)
    import cv2
    cv2.setNumThreads(1)
    a=np.array(img.convert('RGB'))[:,:,::-1].copy()
    if a.shape[0]<15 or a.shape[1]<15: return '',0
    hits,_=OCR(a)
    if not hits:return '',0
    return '\n'.join(h[1] for h in hits),round(float(np.mean([h[2] for h in hits])),3)

def network_ip(text):
    # Exclude OCR fragments such as IIPX and iP{ in probability formulae.
    return bool(re.search(r'(?i)(?<![a-z])ip(?![a-z])|ipv[46]',text) and
                re.search(r'(?i)网络|地址|协议|分组|报文|数据报|路由|子网|TCP|UDP|IPv[46]|网关|链路|掩码|互联网|首部|数据包|网段|主机号',text))

def supported_tag(term,text):
    if term=='IP':return network_ip(text)
    if term=='内存':
        return bool(re.search(r'内存(?!在)|内存(?:在|有).{0,12}(?:地址|进程|分配|操作系统|页表|读写|访问)',text))
    if term=='矛盾' and re.search(r'与题意矛盾|矩阵|零点|函数|r\(A\)',text):
        return bool(re.search('辩证|矛盾的|主要矛盾|基本矛盾|矛盾论|对立统一',text))
    return True

def tags(text):
    txt=norm(text)
    return [k for k in TERMS if (k.lower() in txt and (k!='秩' or '矩阵' in txt)
        and supported_tag(k,text))][:9]

def chunktext(text):
    for part in re.split(r'\n\s*\n|(?=^#{1,4}\s)',text,flags=re.M):
        if part.strip():
            for i in range(0,len(part),680):
                t=part[i:i+720].strip()
                if t:yield t

def picture_turn(attr):
    # DrawingML angles are clockwise in 1/60000 degree. Ignore small decorative tilts.
    pic=next(attr.getparent().iterancestors('{*}pic'),None)
    if pic is None:return 0
    x=pic.find('./{*}spPr/{*}xfrm')
    if x is None:return 0
    try:rot=int(x.get('rot','0'))
    except ValueError:return 0
    return (rot//60000)%360 if rot%5400000==0 else 0

def word_units(path):
    with ZipFile(path) as z:
        if sum(a.file_size for a in z.infolist())>1_500_000_000:raise ValueError('解压后超过 1.5 GB')
        rel={r.get('Id'):r.get('Target') for r in xml(z,'word/_rels/document.xml.rels')
             if r.get('TargetMode')!='External' and r.get('Type','').endswith('/image')}
        pars=[]
        for i,p in enumerate(xml(z,'word/document.xml').iter('{*}p'),1):
            t=''.join(x.text or '' for x in p.iter('{*}t')).strip()
            ids=p.xpath('.//*[local-name()="blip"]/@*[local-name()="embed"] | .//*[local-name()="imagedata"]/@*[local-name()="id"]')
            media=[posixpath.normpath(posixpath.join('word',rel[k])).lstrip('/') for k in ids if k in rel]
            media=list(zip(media,[picture_turn(k) for k in ids if k in rel]))
            pars.append((i,t,media))
    for i,t,media in pars:
        if media:
            yield dict(loc=f'第 {i} 段',text=t,media=[(f'第 {i} 段',m) for m in media])
        elif t and not re.fullmatch(r'(?i)(?:new|care|[a-d])?\s*ok',t):
            for s in chunktext(t):yield dict(loc=f'第 {i} 段',text=s)

from functools import lru_cache

@lru_cache(maxsize=32)
def word_turns(key):
    path=DATA/key/'source.docx'
    if not path.is_file():return {}
    out={}
    try:
        for u in word_units(path):
            if 'media' in u:out[u['loc']]=[angle for loc,(name,angle) in u['media']]
    except Exception:
        # A missing or unreadable source must not prevent reading its existing previews.
        return {}
    return out

def image_turns(part):
    if not part['imgs']:return []
    angles=word_turns(part['doc'])
    seen=Counter()
    total=Counter(loc for loc,_ in part['imgs'])
    default=[]
    for loc,_ in part['imgs']:
        values=angles.get(loc,[])
        default.append(values[seen[loc]] if len(values)==total[loc] else 0)
        seen[loc]+=1
    return default

def units(path):
    ext=path.suffix
    if ext=='.pdf':yield from pdf_units(path,chunktext)
    elif ext=='.docx':yield from word_units(path)
    elif ext in ('.jpg','.jpeg','.png','.webp','.bmp'):yield dict(loc='原始图片',single=True,text='')
    elif ext in ('.md','.txt'):
        try:s=path.read_text('utf-8-sig')
        except UnicodeError:s=path.read_text('gb18030')
        for i,t in enumerate(chunktext(s),1):yield dict(loc=f'第 {i} 节',text=t)
    else:raise ValueError('不支持此格式')

def get_title(body,loc):
    rows=[t.strip('# *') for t in body.splitlines() if not t.startswith('【')]
    def score(s):
        if any(k in s for k in ('不跳步','关注','三连','题目录','查看答案','分享','手机','公众号','解析中心','大学考试','考研培训','大学学习','考研数学真题','数学解析','新东方')):return -100
        if re.fullmatch(r'[\d\s:：.、-]+',s):return -100
        return min(16,len(re.findall('[一-龥]',s)))+3*bool(tags(s))+6*bool(re.match(r'^(设|已知|若|求|证明|函数|例|假设|给定|第)',s))
    valid=[(score(t)-i*.65,t) for i,t in enumerate([t for t in rows if len(t)>=4][:15])]
    if not valid:return loc+' · 识别待校对'
    best,title=max(valid)
    if best<=0:
        return next((s[:58] for s in rows if len(s)>=6 and score(s)>=0),loc+' · 识别待校对')
    return title[:58]

def index_text(title,labels,body,hint):
    head=encode(title+' '+','.join(labels)+' '+hint+' '+body[:240])
    return b''.join(v.tobytes() for v in (head,*windows(body)))

def process(key):
    d=getdoc(key)
    if not d:return
    home=DATA/key
    src=home/('source'+d['ext'])
    with conn() as c:c.execute("update docs set state='parsing',err='' where id=?",(key,))
    things=list(units(src))
    if not things or len(things)>12000:raise ValueError('无可解析内容或超过 12000 个片段')
    first=recommend(d['name'],' '.join((u.get('title','')+' '+u['text']) for u in things))
    with conn() as c:
        c.execute("update docs set total=?,state='indexing',suggested=?,reasons=? where id=?",
         (len(things),first['suggested'],pack(first['candidates']),key))
        done={r[0] for r in c.execute('select pos from cards where doc=?',(key,))}
    from contextlib import ExitStack
    with ExitStack() as stack:
        if src.suffix=='.docx':z=stack.enter_context(ZipFile(src))
        if src.suffix=='.pdf':pdf=stack.enter_context(pdfplumber.open(src))
        for pos,u in enumerate(things):
            if pos in done:continue
            if not getdoc(key):return
            pics=[]; texts=[u['text']] if u['text'] else []; probs=[]
            def pic(im,location,native=False,angle=0):
                img=ImageOps.exif_transpose(im).convert('RGB')
                img.thumbnail((1800,2200))
                f=f'{pos}_{len(pics)}.webp'
                img.save(home/f,quality=91,method=2)
                pics.append([location,f])
                if native:return
                t,prob=recognize(img.rotate(-angle,expand=True) if angle else img)
                probs.append(prob)
                if t or (src.suffix=='.docx' and len(u.get('media',[]))>1):texts.append('【'+location+' · OCR】\n'+t)
            if 'single' in u:
                with Image.open(src) as img:pic(img,'原图')
            for label,(name,angle) in u.get('media',[]):
                try:
                    with Image.open(io.BytesIO(z.read(name))) as im:pic(im,label,angle=angle)
                except (OSError,KeyError):
                    texts.append('该嵌图格式无法解析，请查看原件')
                    probs.append(0)
            for j,(n,box) in enumerate(u.get('crops',[])):
                pg=pdf.pages[n-1]
                scale=min(2.3,2100/max(pg.height,pg.width))
                im=pg.to_image(resolution=72*scale).original
                if box:im=im.crop(tuple(round(k*scale) for k in box))
                pic(im,f'PDF 第 {n} 页',u.get('native') and u['native'][j])
                pg.close()
            body='\n\n'.join(texts)[:25000]
            title=u.get('title') or get_title(body,u['loc'])
            labels=list(dict.fromkeys(u.get('labels',[])+tags(title+' '+body)))
            hint=u.get('hint','')
            vector=index_text(title,labels,body,hint)
            with conn() as c:
                if not c.execute('select id from docs where id=?',(key,)).fetchone():return
                c.execute('insert into cards values(?,?,?,?,?,?,?,?,?,?,?,?,0)',(uid(),key,pos,title,u.get('section',''),u['loc'],body,pack(pics),pack(labels),hint,min(probs,default=1),vector))
                c.execute('update docs set progress=progress+1 where id=?',(key,))
            if (pos+1)%50==0:print(d['name'],pos+1,len(things),flush=True)
    with conn() as c:
        text=' '.join(r[0]+' '+r[1][:800] for r in c.execute('select title,body from cards where doc=?',(key,)))
        result=recommend(d['name'],text)
        from study import rebuild
        rebuild(c,key)
        c.execute("update docs set state='ready',suggested=?,reasons=? where id=?",(result['suggested'],pack(result['candidates']),key))
    print('READY',d['name'],len(things),result['suggested'],flush=True)

def run_job(key):
    try:process(key)
    except Exception as exc:
        traceback.print_exc()
        with conn() as c:
            c.execute("update docs set state='error',err=? where id=?",(type(exc).__name__+' · 请检查格式或文件是否加密',key))

def register_file(user,path,name,subject=''):
    with path.open('rb') as f:sha=hashlib.file_digest(f,'sha256').hexdigest()
    key=uid()
    ext=Path(name).suffix.lower()
    with conn() as c:
        c.execute('begin immediate')
        old=c.execute('select id from docs where owner=? and sha=?',(user,sha)).fetchone()
        if old:return old[0],False
        home=DATA/key
        home.mkdir()
        try:
            shutil.copyfile(path,home/('source'+ext))
            c.execute('insert into docs(id,owner,name,sha,ext,subject,created) values(?,?,?,?,?,?,?)',(key,user,name,sha,ext,subject,time.time()))
        except Exception:
            shutil.rmtree(home,ignore_errors=True)
            raise
    return key,True
