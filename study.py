"""Derived study index. Source cards, vectors and personal records stay intact."""
from core import *
import re, unicodedata
from PIL import Image
import numpy as np

import pairing
VERSION=4
CHEB='切比雪夫不等式'
def compact(s):
    return re.sub(r'\s+','',unicodedata.normalize('NFKC',s)).lower().replace('−','-').replace('⩾','≥').replace('⩽','≤')

def method_key(s):
    x=compact(s)
    x=re.sub(r'^(?:请|能否|帮我|找出|找一下|找|搜索|搜|看看|一下|有哪些题目|有哪些题|哪些题目|哪些题|需要|适合|会|用到了|用到|运用了|考查了|考察了|能用到|能用|使用了|涉及了)+','',x)
    x=re.sub(r'^(?:帮我|找出|查找|搜索|涉及|关于|考查|考察|使用|用到|运用|用|有关|请|有哪些|包含|能用|能用到|适合|需要|哪些题用到|求)+','',x)
    x=re.sub(r'(?:的|相关|有关|题型|题目|习题|例题|真题|练习|有哪些|有哪些题|有哪些题目|的题|的应用|知识点|应用题|题|[?？。])+$','',x)
    x=re.sub(r'^(?:与|和|有关的|使用了|能用到|用到了|求解|相关的)+','',x)
    if re.fullmatch(r'(?:切比(?:雪|舍|肖)夫|车比雪夫|cheby(?:sh|ch)ev)(?:不等式|inequality)?',x):return CHEB
    return x

def analyze(raw):
    """Rules use independent evidence from givens and target. They predict a useful method, never a proof."""
    x=compact(raw).replace('\\geq','≥').replace('\\leq','≤').replace('>=','≥').replace('<=','≤').replace('\\varepsilon','ε').replace('\\epsilon','ε')
    x=x.replace('\\mu','μ').replace('\\sigma','σ').replace('\\bar{x}','x̄').replace('\\left','').replace('\\right','')
    x=x.replace('\\le','≤').replace('\\ge','≥').replace('\\vert','|').replace('\\mid','|').replace('\\lt','<').replace('\\gt','>')
    out={}
    def has(p):return re.search(p,x) is not None
    def add(name,why):
        out[name]=dict(kind='explicit' if compact(name) in x else 'inferred',why=why)
    for name in ('规范正交基','标准正交化','矩阵的迹','相似对角矩阵',CHEB,'方向向量','法向量','直线投影','平面束','旋转曲面','中心极限定理','大数定律','全概率公式','贝叶斯公式','马尔可夫不等式','格林公式','拉格朗日中值定理','泰勒公式','分部积分法','高斯公式','二项分布'):
        if compact(name) in x:add(name,'原文或转写出现完整名称')
    if has(r'迹tr\(|tr\(a\)') and has('矩阵') and '矩阵的迹' not in out:add('矩阵的迹','题干含矩阵及迹的记号 tr(A)')
    mean=has(r'期望|均值|平均值|数学期望|e[(\[{]?[xyξ]|μ')
    var=has(r'(?<!协)方差|标准差|d[(\[{][xyξ]|d[xyξ][=为是≤≥]|var[(\[]?[xyξ]|σ(?:\^?2)?')
    if re.search(r'(?<![a-zA-Z])D[XYξ](?![a-zA-Z])',raw):var=True
    prob=has(r'概率|p[({\[|]|随机变量|p\\\{|可能性')
    bound=has(r'上界|下界|估计|估算|至少|至多|不低于|不超过|不大于|不小于|保证|界限|最多|最少|≥|≤')
    bound=bound or has('最大值|最小值|最大可能|最小可能|上限|下限|最坏情况|至多为|至少为')
    interval=has(r'[<>≤≥]x[<>≤≥]|[|∣]x[|∣]|[|∣]x[−-].{1,18}[|∣]|偏离|相差|落在|在.{1,14}(?:之间|以内)')
    dev=interval or has(r'偏离|偏差|距离均值|相差|误差|离差|绝对值|[|∣]x.{0,18}[-+].{0,22}[|∣]|在.{1,20}(?:之间|以内|范围内)|落在|区间')
    exact=has(r'正态分布|~n\(|φ\(|精确概率|精确值|正态近似|中心极限|置信区间')
    rate=has(r'合格率|次品率|成品率|频率|成功率|命中率|比例|抽检|样本率|及格率|发生率')
    rates=[float(a)/100 if b else float(a) for a,b in re.findall(r'(?<![\d.])(\d+(?:\.\d+)?)\s*(%)?',x[:180]) if b or a.startswith('0.')]
    centered=any(0<lo<m<hi<1 and abs(lo+hi-2*m)<.0001 for m,lo,hi in zip(rates,rates[1:],rates[2:]))
    if has('概率密度|协方差|分布函数') and not has('概率界|概率上界|概率下界|偏离|误差'):exact=True
    if CHEB not in out and not exact and prob and bound and (not has('概率密度|cov\\(') or has('概率界|偏离均值|概率上界')):
        if mean and var and (dev or has(r'概率(?:的)?[上下]界|[上下]界.{0,8}概率')):
            add(CHEB,'已知均值和方差或标准差，要求估计偏离均值的概率界')
        elif rate and (centered or has(r'偏差|偏离|相差|误差|相差不超过')) and has(r'多少|至少|最少|样本量|容量|保证|不小于'):
            add(CHEB,'给定总体比例，要求样本比例在允许偏差内达到指定概率，可用方差估计保守界')
        elif has(r'独立同分布|独立重复|样本均值|样本平均') and dev and var:
            add(CHEB,'样本均值、方差和误差概率界同时出现')
        elif has(r'[|∣]x-.*[|∣]') and var and has('ε|μ|e\\(?x'):
            add(CHEB,'绝对偏差概率与方差界同时出现')
    if CHEB not in out and not exact and prob and mean and var and interval and has('求|估计|至少|至多|证明|界'):
        add(CHEB,'已知均值与方差，询问区间概率或绝对偏差，可估计保守界')
    if CHEB not in out and not exact and has('随机变量|独立重复|独立同分布|独立试验') and prob and has('偏离|偏差|频率|误差|相差') and bound and has('样本量|多少次|至少.{0,10}次|试验次数|不小于'):
        add(CHEB,'重复试验中要求控制频率偏差及概率，可估计样本量的充分条件')
    if not var and mean and has(r'非负随机变量|随机变量.{1,6}非负') and bound and prob and not dev:
        add('马尔可夫不等式','非负随机变量的期望与单侧尾概率上界')
    if has('独立同分布|相互独立|独立重复') and has('lim|→∞|趋于无穷') and has('φ\\(|标准正态') and has('∑|求和|样本均值|样本平均'):
        add('中心极限定理','独立变量的和或均值经标准化后取正态分布极限')
    if has('已知|设|有') and has('次品|不合格|阳性|患病') and has('来自|出自|由哪|属于') and has('概率|可能性'):
        add('贝叶斯公式','由观察结果反推来源的条件概率')
    if has('直线') and has('平面') and has('投影') and has('方程|求'):
        for name in ('直线投影','方向向量','法向量'):
            if name not in out:add(name,'求直线在平面上的投影方程，可利用直线方向与平面法向的关系')
    if has('缺陷率|次品率|合格率|患病率|阳性率|概率') and has('抽到|抽出|任取|随机抽|随机取') and has('来自|由.{0,6}生产|属于') and has('甲|乙|车间|厂家|工厂|生产线|袋|箱'):
        if has('已知.{0,12}(?:次品|不合格|合格|阳性)|发现|结果为|取出的是|来自.{0,6}的概率'):
            add('贝叶斯公式','已观察到样本属性，反推来源概率')
        else:add('全概率公式','按互斥来源分组，结合组内概率计算总体概率')
    if has('闭曲面|外侧|内侧') and has('曲面积分') and has('dydz|dzdx|通量|第二类'):
        if '高斯公式' not in out:add('高斯公式','定向曲面的通量积分可考虑补面后使用散度定理')
    if has('曲线积分|dx.*dy') and has('正向|逆时针|顺时针|闭曲线|封闭曲线') and not has('曲面积分|dz'):
        if '格林公式' not in out:add('格林公式','平面闭曲线的定向线积分可考虑转为二重积分')
    if has('无穷小|极限|lim') and has('高阶|展开|麦克劳林|等价无穷小') and has('sin|cos|ln|tan|exp|e\\^'):
        if '泰勒公式' not in out:add('泰勒公式','初等函数极限中需要比较高阶项或展开式')
    if has('连续') and has('可导') and has('存在|证明') and has('ξ|至少一点|至少有一点') and has(r"f['′]") and has('f\\(b\\)-f\\(a\\)|差商'):
        add('拉格朗日中值定理','闭区间连续、开区间可导，结论涉及端点差与中间点导数')
    return out

def clean_body(r):
    return re.sub(r'【[^】\n]*OCR】','',r['body']).strip()
def adjacent(a,b):
    if not a or a['doc']!=b['doc'] or b['pos']!=a['pos']+1:return False
    if '段' in a['loc'] and '段' in b['loc']:
        return int(re.findall(r'\d+',b['loc'])[0])-int(re.findall(r'\d+',a['loc'])[-1])==1
    return True
def joins(a,b):
    if not adjacent(a,b):return False
    x=compact(clean_body(a));y=compact(clean_body(b))
    if not x or not y or len(x)>500:return False
    question=re.search(r'设|求|问|试证|证明|方程|计算|下列|多少|[?？]|[.。]则|题目|已知',x)
    if not question or re.search(r'【解析】|第一步|解法[:一]|^解[:：]',x):return False
    n1=re.search(r'(?:^|[^\d])(\d{1,2})[.、](?:设|求|已知|计算|证明)',x[:55])
    n2=re.search(r'(\d{1,2})[.、]【?(?:解|答案)',y[:65])
    if n2 and n1:return n1[1]==n2[1]
    if re.search(r'^(?:\(?\d+\)?[.、])?(?:设|求|试证|证明|已知[xyz])',y):return False
    if re.search(r'^(?:【?(?:解析|解答|解法|答案|证明过程)】?|解[:：]|第一步|由题(?:意|可知)|根据题意|由已知|因为|//因为)',y):return True
    if '投影' in x and '投影' in y and '直线' in x and '平面' in y:return True
    if '平面' in x and '直线' in x and '平面束' in y[:45]:return True
    if '旋转' in x and '旋转' in y and '直线' in y[:45]:return True
    return False

def follow(last,r):
    if not adjacent(last,r):return False
    y=compact(clean_body(r))
    if re.match(r'^(?:第[二三四五六七八九2-9]步|接上页|续解|解答续|综上可得|代入上式)',y):return True
    if re.search(r'第[二三四五六七八九2-9]步[:、]',y[:60]) and not re.search('(?:设|已知|求证).{1,18}(?:若|则)',y[:50]):return True
    if re.match(r'^(?:因此[,，]|根据对称性|事实上[,，]|故[(",a-z]|从而|于是|所以[,，])',y):return True
    if re.match(r'^第\d+章',y) and '曲面' in clean_body(last) and 'dydz' in y and not re.search(r'\d+[.、]设',y):return True
    return False

def title_for(r,topics,boundary=0):
    if r['edited']:return r['title']
    raw=clean_body(r)
    if boundary:
        chunks=re.split(r'【[^】\n]*OCR】',r['body'])
        raw='\n'.join(chunks[:boundary+1]) if len(chunks)==len(json.loads(r['imgs']))+1 else ''
    text=compact(raw)
    if '规范正交基' in text or '标准正交基' in text:return '求向量空间的一组规范正交基'
    if re.search(r'特\d?征向量',text) and re.search(r'迹tr|矩阵的迹',text):return '由特征向量求矩阵的迹'
    if '不可逆矩阵' in text and '线性无关' in text and 'aα=β' in text and 'aβ=α' in text:return '由线性无关向量求相似对角矩阵'
    if '直线投影' in topics and '投影' in text:return '求直线在平面上的投影方程'
    if '曲面积分' in text and '旋转' in text:return '旋转曲面的曲面积分'
    if CHEB in topics and not r['edited']:
        if re.search('合格率|次品率|成功率|频率',text):return '样本比例的概率保证与样本量估计'
        if '二项分布' in text:return '独立二项随机变量之和的概率界'
        if '简单随机样本' in text and '∑' in text:return '样本平方和的概率下界'
    if boundary and r['title'] not in raw:
        from pipeline import get_title
        if len(re.findall('[一-龥]',raw))<4:return r['loc']+' · 题目原图'
        return get_title(raw,r['loc'])
    return r['title']

def split_mark(r):
    """A gap above clearly colored handwriting on an image with a printed question."""
    imgs=json.loads(r['imgs'])
    if len(imgs)!=1 or not re.search('多少|求|证明|下列|设|问',clean_body(r)[:120]):return 0
    try:
        with Image.open(DATA/r['doc']/imgs[0][1]) as src:
            if src.height<300:return 0
            src.thumbnail((800,1000))
            a=np.array(src.convert('RGB'),dtype=np.int16)
    except OSError:return 0
    h=len(a);red=((a[:,:,0]-a[:,:,1]>65)&(a[:,:,0]-a[:,:,2]>50)).mean(axis=1)
    ink=(a.min(axis=2)<155).mean(axis=1)
    starts=np.flatnonzero(red>.018)
    if len(starts)<8 or not .065<starts[0]/h<.65:return 0
    start=int(starts[0])
    dark=np.flatnonzero(ink[:start]>.015)
    if len(dark)<8 or start-dark[-1]<5:return 0
    return round(float(start+dark[-1])/(2*h),5)

def rebuild(c,doc):
    d=c.execute('select * from docs where id=?',(doc,)).fetchone()
    if not d:return
    rows=c.execute('select * from cards where doc=? order by pos',(doc,)).fetchall()
    choices={(r['card'],r['concept']):r['action'] for r in c.execute('select s.* from study_choices s join cards b on b.id=s.card where b.doc=?',(doc,))}
    blocks=pairing.word_blocks(doc) if d['ext']=='.docx' else {}
    groups=[];reasons={}
    for r in rows:
        why=''
        choice=choices.get((r['id'],'@pair'))
        if groups and choice!='split':
            g=groups[-1];prev=g[-1]
            if choice=='join' and prev['pos']+1==r['pos']:why='资料所有者手动关联'
            elif d['ext'] in ('.docx','.txt','.md','.pdf') and not any(t['section'] or t['hint'] for t in (g[0],r)) and adjacent(prev,r):
                legacy=joins(g[0],r) if len(g)==1 else len(g)<6 and follow(prev,r)
                why=pairing.reason(g,r,blocks,legacy)
        if why:
            groups[-1].append(r)
            reasons[r['id']]=why
        else:groups.append([r])
    c.execute('delete from study_index where card in (select id from cards where doc=?)',(doc,))
    for group in groups:
        head=group[0];raw='\n'.join(clean_body(r) for r in group)
        tags=analyze(raw) if not head['section'].startswith('知识点 ') else {}
        for name in list(tags):
            choice=next((choices[(p['id'],name)] for p in group if (p['id'],name) in choices),None)
            if tags[name]['kind']=='inferred':
                if choice=='hide':del tags[name]
                elif choice=='confirm':tags[name]['kind']='confirmed'
        for name,v in tags.items():
            if v['kind']=='explicit':
                v['why']='原文含该词' if compact(name) in compact(clean_body(head)) else '关联解答中出现该词'
        cut=split_mark(head) if tags and not head['section'] and len(group)==1 else 0
        boundary=pairing.image_boundary(head,blocks)
        manual=choices.get((head['id'],'@boundary'))
        if manual is not None and manual.isdigit() and int(manual)<len(json.loads(head['imgs'])):
            boundary=int(manual)
        label=title_for(head,tags,boundary)
        warning=pairing.incomplete(group)
        orphan=not boundary and not head['section'] and bool(pairing.ANSWER.match(pairing.text(head))) and not re.match(r'解答[·•]第\d+题',pairing.text(head))
        review='题干待核对' if orphan else '步骤待核对' if warning else ''
        if (not review and not boundary and manual is None and not head['section'] and not head['hint']
            and d['ext']=='.docx' and len(json.loads(head['imgs']))>1 and not pairing.protected(pairing.text(head))):
            review='多图未分区'
        for r in group:
            info=dict(reason=reasons.get(r['id'],''),boundary=boundary if r==head else 0,warning=warning if r==head else '')
            if r==head:
                info.update(inverted=boundary==1 and manual is None and pairing.inverted_solution(head),review=review,orphan=orphan,manual=manual is not None,solutions=[p['loc'] for p in group[1:]])
            c.execute('insert into study_index(card,root,label,concepts,cut,version,pair_info) values(?,?,?,?,?,?,?)',(r['id'],head['id'],label,pack(tags),cut,VERSION,pack(info)))

def initialize():
    with conn() as c:
        c.executescript("""
        create table if not exists study_index(card text primary key references cards(id) on delete cascade,
          root text references cards(id) on delete cascade,label text,concepts text,cut real,version int);
        create index if not exists study_root on study_index(root);
        create table if not exists study_choices(card text references cards(id) on delete cascade,
          concept text, action text,primary key(card,concept));
        """)
        if 'pair_info' not in {r['name'] for r in c.execute('pragma table_info(study_index)')}:
            c.execute("alter table study_index add column pair_info text default '{}'")
        missing=c.execute("""select distinct b.doc from cards b join docs d on d.id=b.doc left join study_index s on b.id=s.card
            where d.state='ready' and (s.version is null or s.version<>?)""",(VERSION,)).fetchall()
        for r in missing:rebuild(c,r[0])

def group_rows(c,r):
    rows=c.execute("""select b.*,s.root,s.label,s.concepts,s.cut,s.pair_info from cards b join study_index s on b.id=s.card
        where b.doc=? and s.root=(select root from study_index where card=?) order by b.pos""",(r['doc'],r['id'])).fetchall()
    return rows or [r]
