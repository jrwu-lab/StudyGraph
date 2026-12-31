"""Geometry-aware PDF import. Preserve source crops independently from text."""
import re
from collections import Counter
import pdfplumber

HEADER=re.compile(r'^(知识点|考点|例题|专题|要点|习题)\s*[#第]?\s*(\d{1,5})\s*[、.：:]?\s*(.*)$')
def page_label(page):
    digits=[int(w['text']) for w in page.extract_words() if w['top']>page.height*.94 and re.fullmatch(r'\d{1,4}',w['text'])]
    return digits[0] if len(digits)==1 else None

def prose(lines,box):
    out=[]
    for i,line in enumerate(lines):
        t=line['text'].strip()
        prev=lines[i-1]
        # Only join wrapped lines close to the right margin. Preserve lists.
        if out and prev['x1']>=box[2]-19 and line['x0']<=box[0]+16 and not re.search(r'[。；：！？]$',out[-1]) and not re.match(r'^(?:\d+[.、]|[（(]\d+|[①-⑩])',t):
            out[-1]+=t
        else:out.append(t)
    return '\n'.join(out).strip()

def icon(a):
    """Conservative color + shape test for embedded check and cross pictograms."""
    from PIL import Image
    import numpy as np
    w,h=a['srcsize']
    if not 12<=w<=512 or not .9<=w/h<=1.1 or a['bits']!=8:return ''
    raw=a['stream'].get_data()
    if len(raw)!=w*h*3:return ''
    rgb=np.asarray(Image.frombytes('RGB',(w,h),raw).resize((32,32)),dtype='int16')
    r,g,b=rgb.transpose(2,0,1)
    y,x=np.indices(r.shape)/31
    red=(r>140)&(r>g+90)&(r>b+90)
    diagonal=(np.minimum(abs(y-x),abs(x+y-1))<.13)&(x>.09)&(x<.91)&(y>.09)&(y<.91)
    if (red&diagonal).sum()/(red|diagonal).sum()>.62:return '✗'
    green=(g>105)&(g>r+65)&(g>b+55)
    white=(r>210)&(g>210)&(b>210)
    if green.mean()>.43 and .04<white.mean()<.22:
        if all(white[max(0,j-2):j+3,i-2:i+3].any() for i,j in [(9,16),(13,21),(17,16),(21,10)]):return '✓'
    return ''

def annotate(lines,images):
    if not lines:return
    for a in images:
        if a['width']>22 or a['height']>22:continue
        cy=(a['top']+a['bottom'])/2
        row=min(lines,key=lambda l:abs((l['top']+l['bottom'])/2-cy))
        if not row['top']-1<cy<row['bottom']+1:continue
        mark=icon(a)
        if not mark:continue
        if a['x0']>=row['x1']-2:row['text']+=' '+mark
        elif a['x1']<=row['x0']+2:row['text']=mark+' '+row['text']

def frames(p):
    boxes=sorted((b for b in p.curves+p.rects if b['width']>.28*p.width and b['height']>.065*p.height),
                  key=lambda b:b['width']*b['height'])
    if len(boxes)>160:return []
    found=[]
    for b in boxes:
        box=(b['x0'],b['top'],b['x1'],b['bottom'])
        if any(box[0]<=r['box'][0]+1 and box[1]<=r['box'][1]+1 and box[2]>=r['box'][2]-1 and box[3]>=r['box'][3]-1 for r in found):continue
        crop=p.crop(box,strict=False)
        lines=crop.extract_text_lines(return_chars=False)
        if len(lines)<2:continue
        m=HEADER.match(lines[0]['text'].strip())
        if not m or (len(lines)==2 and not m[3] and not crop.images):continue
        name,num,title=m.groups()
        start=1 if title else 2
        title=title or lines[1]['text'].strip()
        if not title or len(title)>100:continue
        annotate(lines[start:],crop.images)
        found.append(dict(section=name+' '+num,title=title,box=box,text=prose(lines[start:],box),num=int(num)))
    return sorted(found,key=lambda x:(x['num'],round(x['box'][0]/30),x['box'][1]))

def concepts(title,body):
    fields=[title]
    for line in body.splitlines():
        m=re.fullmatch(r'([\u4e00-\u9fff]{2,14})[（(]([^（）()]{2,12})[）)]',line)
        if m:
            fields.append(m[1])
            if not re.search('地位|作用|阶段|时期|简称',m[2]):fields.append(m[2])
        m=re.fullmatch(r'[^：:]{2,18}[：:]([\u4e00-\u9fff]{2,10})[。]?',line)
        if m:fields.append(m[1])
    return list(dict.fromkeys(fields))[:7]

def pdf_units(path,chunktext):
    units=[]
    with pdfplumber.open(path) as f:
        for i,p in enumerate(f.pages,1):
            pageframes=frames(p)
            if pageframes:
                label=page_label(p)
                for row in pageframes:
                    if not units or (units[-1].get('section'),units[-1].get('title'))!=(row['section'],row['title']):
                        units.append(dict(title=row['title'],section=row['section'],text='',crops=[],printed=[],pages=[],native=[]))
                    u=units[-1]
                    u['pages'].append(i)
                    if label is not None:u['printed'].append(label)
                    u['crops'].append((i,row['box']))
                    u['native'].append(bool(row['text']))
                    u['text']=(u['text']+'\n'+row['text']).strip()
            else:
                text=p.extract_text() or ''
                toc=re.search(r'目\s*录|contents',text[:55],re.I) and len(re.findall(r'\d+\s*$',text,re.M))>=4
                # Keep front matter accessible in the original, out of concept search.
                preface='前言' in text[:45] and i<=6
                significant=any(a['width']*a['height']>.04*p.width*p.height for a in p.images)
                if not (toc or preface) or len(f.pages)<3:
                    chunks=list(chunktext(text)) if len(text)>900 else [text]
                    for j,s in enumerate(chunks or ['']):
                        units.append(dict(loc=f'第 {i} 页',text=s,crops=[(i,None)] if j==0 and (significant or len(text)<45) else []))
            p.close()
    structured=[u for u in units if 'pages' in u]
    if not units:
        raise ValueError('仅检测到目录或前言')
    if structured:
        first=structured[0]['pages'][0]
        # Exclude blank dividers and image covers in a structured booklet.
        units=[u for u in units if 'pages' in u or u['text'].strip() or (u['crops'] and u['crops'][0][0]>=first)]
        titles=Counter(u['title'] for u in structured)
        for u in structured:
            join=lambda ns:'、'.join(str(n) for n in dict.fromkeys(ns))
            u['loc']=(f"书第 {join(u['printed'])} 页 · " if u['printed'] else '')+f"PDF 第 {join(u['pages'])} 页"
            u['labels']=concepts(u['title'],u['text'])
            u['labels']+=[t for t,n in titles.items() if n==1 and 3<=len(t)<=18 and t not in u['labels'] and t in u['text']][:4]
    yield from units
