"""Infer exercise boundaries without changing source cards or their IDs."""
import re
import unicodedata
import json
from functools import lru_cache
from zipfile import ZipFile
from core import DATA
from baseline import xml

def norm(s):
    return re.sub(r'\s+','',unicodedata.normalize('NFKC',s)).lower()

def text(r):
    return norm(re.sub(r'【[^】\n]*OCR】','',r['body']))

def number(r):
    m=re.fullmatch(r'第\s*(\d+)\s*段',r['loc'])
    return int(m[1]) if m else None

@lru_cache(maxsize=32)
def word_blocks(doc):
    """Only use short blocks in a document with a repeated, explicit separator.
    A non-image note marks a boundary even if it was retained as a source card.
    """
    path=DATA/doc/'source.docx'
    if not path.is_file():return {}
    try:
        with ZipFile(path) as z:
            root=xml(z,'word/document.xml')
    except Exception:return {}
    blocks=[];run=[];marks=0
    for i,p in enumerate(root.iter('{*}p'),1):
        body=norm(''.join(n.text or '' for n in p.iter('{*}t')))
        img=any(True for _ in p.iter('{*}blip','{*}imagedata'))
        if img:run.append(i)
        if not img or body.endswith('ok'):
            marker=bool(re.fullmatch(r'(?:new|care|[a-d])?ok|.{1,180}ok|[-_=*]{3,}',body))
            if marker:marks+=1
            if run:blocks.append((run,marker))
            run=[]
    if marks<3 or marks<.55*len(blocks):return {}
    return {p:tuple(b) for b,end in blocks if end and 1<=len(b)<=8 for p in b}

ANSWER=re.compile(r'^(?:.{0,16}?(?:\d{1,3}[.、:])?[\[【](?:答案|分析|解析|解答|解|证明|证)[\]】]|(?:\d{1,3}[.、:])?(?:解析|答案|解法|解答|解:|证明过程|推导过程|由题|根据题意|解题思路|【解】)|.{0,10}?@分析|(?:步骤1|第一步|step1)[:.、])')
ASK=re.compile(r'设|求|已知|下列|以下|问|计算|证明|试证|多少|则|[?？]|(?:方程|正交基|多项式|取值范围|渐近线|个数|导数|值)为|正确的是|错误的是|第\d+题|若|最大|最小|选项|幂级数')
NEW=re.compile(r'^(?:第\d+题[.、:]?|(?:例题?|习题)?\d{1,3}[.、])(?:\(?本题|设|已知|求|计算|证明|若|下列|以下|试|将|在|函数|曲线|给定|一)')
STEP=re.compile(r'第([一二三四五六七八九1-9])步|步骤([1-9])|step([1-9])')
def question_id(x):
    m=re.search(r'^(?:例题?|习题)?(\d{1,3})[.、](?!\d)|^第(\d{1,3})题',x)
    return (m[1] or m[2]) if m else None

def answer_id(x):
    if re.match(r'^\d+[.、]分析[^:]',x):return None  # numbered reasoning step
    m=re.match(r'^(\d{1,3})[.、:]【?\[?(?:答案|分析|解析|解答|解|证明|证)',x)
    return m[1] if m else None

def fresh(x):
    if ANSWER.match(x):return False
    return bool(NEW.match(x) or re.match(r'^(?:题目[:：]|第\d+题|例\d+|习题\d+)',x) or
        (re.match(r'^(?:设|若|已知|求|试求|试证|证明|计算|以下|下列)',x) and
         re.search(r'[,。;]则|求|证明|下列|以下|问|\?|填空|选项|正确的是|错误的是|数值|的值',x[:300])))

def protected(x):
    return bool(re.match(r'^(?:图形|表\d|基础公式|结论:|定理|定义|第\d+章|常用|目录|知识点|笔记|题型[一二三])',x))

def reason(group,r,blocks,legacy):
    a=group[0];x,y=text(a),text(r)
    first=len(group)==1
    if not x or not y or protected(x):return ''
    n1=question_id(x);n2=answer_id(y)
    if n1 and n2 and n1!=n2:return ''
    if NEW.match(y) or (question_id(y) and not ANSWER.match(y) and not re.match(r'^\d+[.、](?:先|再|令|由|代入|根据|因为)',y)):return ''
    continuation=y.startswith('已知') and (legacy or re.search(r'第[二三四五六七八九2-9]步',y[:160]))
    if fresh(y) and not continuation:return ''
    if first and ANSWER.match(x) and not re.search(r'题目纠错',x):return ''
    if not first and n2 and any(answer_id(text(p)) not in (None,n2) for p in group[1:]):return ''
    if n1 and n1==n2 and first:return '题号与解答标记一致'
    if first and ANSWER.match(y) and ASK.search(x) and not re.search('【解析】|【答案】',x):
        return '相邻题干与解答标记'
    if legacy:return '题意与相邻解题过程'
    b=blocks.get(number(a))
    if not b or number(r) not in b or len(group)>=8:return ''
    if not first:
        if re.match('^(?:定义|定理|习题|例题|知识点|题型|目录|若.+概率密度函数为:)',y):return ''
        if re.search('第[二三四五六七八九2-9]步|接上页|续解|不跳步解析',y):return '同一分组内的后续步骤'
        return '同一分组的连续解答图'
    if not ASK.search(x) and not re.search('题目纠错|[a-d][.、].*[b-d][.、]|\\(a\\).*\\(b\\)|合同变换|切线方程',x):return ''
    if protected(y) or re.match(r'^(?:设|已知|求|若|计算|试证|下列|以下)',y) and not STEP.search(y[:130]):return ''
    if STEP.search(y) or re.search('(?:【解析】|【答案】|不跳步解析|解得|由题|所以|故|因此|从而|于是|注意到|不妨设|选项错误|推导过程|代入|由已知|由特征值)',y):
        return '同一分组内的推导或步骤'
    # Short handwritten solutions may have very little usable Chinese OCR.
    if re.search(r'[=∫√<>≤≥+*/αβ()∑]|[a-d]错|余子式|转动惯量',y) and not re.search(r'^(?:例|题型|第\d+题)',y):
        return '原稿分隔标记与相邻算式'
    return ''

def inverted_solution(r):
    """A later image starts the proof and has strictly lower cumulative grading marks."""
    if r['section'] or len(json.loads(r['imgs']))!=3:return False
    chunks=[norm(x) for x in re.split(r'【[^】\n]*OCR】',r['body'])[1:]]
    if len(chunks)!=3 or not ASK.search(chunks[0]) or NEW.match(chunks[1]):return False
    if not re.search('【(?:证|解|证明|解析)】',chunks[2][:45]):return False
    grades=[[int(n) for n in re.findall(r'(?<!\d)(\d{1,2})分(?![布子母])',x)] for x in chunks[1:]]
    return min(map(len,grades))>=2 and max(grades[1])<min(grades[0])<=30

def image_boundary(r,blocks):
    """Index of first solution image, or zero when the boundary is uncertain."""
    imgs=json.loads(r['imgs'])
    if len(imgs)<2 or r['section']:return 0
    if inverted_solution(r):return 1
    chunks=[norm(x) for x in re.split(r'【[^】\n]*OCR】',r['body'])[1:]]
    if len(chunks)!=len(imgs):
        # Older imports omitted blank OCR blocks. Require sequential step evidence.
        if (number(r) in blocks and len(imgs)==len(chunks)+1 and len(chunks)>=2
            and chunks[0].startswith('第一步') and '第二步' in chunks[1]):return 1
        return 0
    x=chunks[0]
    if not x:return int(number(r) in blocks and chunks[1].startswith('第一步'))
    if protected(x) or ANSWER.match(x):return 0
    for i,y in enumerate(chunks[1:],1):
        if re.fullmatch(r'\(?c\)?\.?\(?d\)?\.?',y) or re.match(r'^\(c\).{0,80}\(d\)',y):continue
        if NEW.match(y) or (question_id(x) and answer_id(y) and question_id(x)!=answer_id(y)):return 0
        if number(r) in blocks and not fresh(y):
            if re.search(r'^(?:首先判断|举特例|.{0,12}解析\(|.{1,20}的秩条件对于|由.{1,16}可知|已知条件:|.{0,15}对应的实对称矩阵为)|标准化后:|解得特征根|关键结论:|综上所述|本题选|^\(i\)由已知',y):return i
            if ASK.search(x) and re.search(r'第一步:|step1:|【解】', ''.join(chunks[i+1:])) and re.match(r'^(?:条件|周期|\([li1]\)求)',y):return i
        if ANSWER.match(y) or re.search(r'【(?:解析|解|答案|思路分析|证)】|@分析|第一步|步骤1:|由题意|解法一|推导过程|^由题可知|^根据题意|^解答|^解析',y[:90]):
            return i
        if number(r) in blocks and ASK.search(x) and ('对于(a)' in y or not fresh(y)) and re.search(r'所以|即有|于是|解得|因此|从而|故|代入|由.*可知|步骤|第[二三四]步|选项|得出|则有|方法一|可得|解:|证明:|对于\(a\)',y):
            return i
        break
    return 0

def incomplete(group):
    if len(group)<2 or (len(json.loads(group[0]['imgs']))>1 and not STEP.search(text(group[0]))):return ''
    steps=[next(v for v in m.groups() if v) for r in group for m in STEP.finditer(text(r))]
    if steps and steps[0] not in ('一','1','二','2') and not any(s in ('一','1') for s in steps):
        return '已关联原稿中的解答，最早识别到“第'+steps[0]+'步”。前面的步骤可能未收录，请核对原图。'
    return ''
