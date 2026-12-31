"""Isolated regression of concept inference, pairing, indexing and access checks."""
import os, secrets, shutil
from pathlib import Path
os.environ['STUDY_DATA']='tmp/test-method-'+secrets.token_hex(6)
from app import app
from fastapi.testclient import TestClient
from core import *
from study import analyze, CHEB, method_key
positive=[
    'X的期望为100，方差为4，求P(90<X<110)的下界。',
    '已知EX=2，DX=4，求P(|X-2|≥3)的上界。',
    '设随机变量X，E(X)=0，D(X)=1，求P{|X|≥2}的最大值',
    '设生产线的次品率为0.15，至少抽多少件能让次品率在12%与18%之间的概率不小于95%？',
    '已知 E(X)=8，Var(X)=9，至少有多大概率在5与11之间？',
    '独立试验需要多少次，才能保证频率偏离真实概率不超过0.01的概率不低于95%？',
    '某设备的寿命均值为300小时，标准差为10，估计寿命落在指定区间的概率下界。'
]
negative=[
    '已知期望和方差，求二阶原点矩。',
    '已知X服从正态分布，期望为10，方差为4，求P(|X-10|≥2)的精确值。',
    '产品合格率为0.9，随机抽取10件，求其中正好有8件合格的概率。',
    '求随机变量 X、Y 的协方差及相关系数。',
    '设非负随机变量 X，期望为3，估计 P(X≥5) 的上界。',
    '设样本均值满足正态分布，求95%置信区间。',
    '在直角坐标系中求两条直线的夹角。'
]
def test():
    for q in positive:assert analyze(q).get(CHEB,{}).get('kind')=='inferred',q
    for q in negative:assert CHEB not in analyze(q),q
    assert '马尔可夫不等式' in analyze(negative[4])
    assert '方向向量' in analyze('求直线在给定平面上的投影方程')
    assert '格林公式' in analyze('沿正向闭曲线计算曲线积分')
    assert '中心极限定理' in analyze('相互独立的变量求和，n→∞时标准正态极限是多少')
    for q in ['有哪些题用到了切比雪夫不等式？','切比雪夫','Chebyshev','切比雪夫不等式相关题目']:assert method_key(q)==CHEB,q
    print('OK: 7 positive, 7 negative, 4 other method checks and 4 query forms')
    H={'X-StudyGraph':'1'}
    with TestClient(app) as a,TestClient(app) as b:
        def call(c,path,data):
            resp=c.post('/api/'+path,json=data,headers=H);assert resp.status_code==200,(path,resp.text)
            return resp.json()
        def upload(body):
            result=a.post('/api/import',headers=H,files={'file':('习题.md',body.encode('utf8'))})
            k=result.json()['id']
            for i in range(160):
                d=getdoc(k)
                if d['state']=='ready':return k
                assert d['state']!='error'
                time.sleep(.1)
            raise TimeoutError(k)
        for n,c in enumerate((a,b)):call(c,'auth/register',dict(name=str(n),password=secrets.token_urlsafe(20)))
        doc=upload(positive[0])
        def get(c,q=CHEB):return call(c,'search',dict(q=q))['hits']
        row=get(a)[0];k=row['id']
        assert row['reason']=='推断考点' and not get(b)
        assert get(a,'有哪些题用到了切比雪夫不等式？')[0]['id']==k
        token=call(a,'share/create',dict(doc=doc))['code']
        call(b,'share/join',dict(code=token))
        assert get(b)[0]['id']==k
        path='card/'+k+'/concept'
        assert b.post('/api/'+path,json=dict(concept=CHEB,choice='confirm'),headers=H).status_code==403
        call(a,path,dict(concept=CHEB,choice='confirm'))
        assert get(a)[0]['reason']=='已确认考点'
        call(a,path,dict(concept=CHEB,choice='hide'))
        assert not get(a)
        call(a,path,dict(concept=CHEB,choice='reset'))
        assert get(a)[0]['reason']=='推断考点'
        call(a,'card/'+k+'/edit',dict(title='矩',body=negative[0],tags=''))
        assert not get(a)
        upload('求直线在平面上的投影方程。\n\n解法：利用方向向量和法向量。')
        key=get(a,'方向向量')[0]['id']
        parts=a.get('/api/card/'+key).json()['parts']
        assert len(parts)==2 and '投影方程' in parts[0]['body'] and '解法' in parts[1]['body']
        assert b.get('/api/card/'+key).status_code==404
        call(a,'card/'+parts[1]['id']+'/unpair',{})
        assert len(a.get('/api/card/'+key).json()['parts'])==1
        child=parts[1]['id']
        link='card/'+child+'/pair'
        call(a,'card/'+child+'/note',{'note':'保留我的原批注'})
        assert a.post('/api/'+link,json=dict(previous=k),headers=H).status_code==400
        token=call(a,'share/create',dict(doc=parts[0]['doc']))['code']
        call(b,'share/join',dict(code=token))
        assert b.post('/api/'+link,json=dict(previous=key),headers=H).status_code==403
        call(a,link,dict(previous=key))
        assert len(b.get('/api/card/'+child).json()['parts'])==2
        assert a.post('/api/'+link,json=dict(previous=key),headers=H).status_code==400
        assert next(r for r in a.get('/api/state').json()['cards'] if r['id']==child)['note']=='保留我的原批注'
        assert next(r for r in b.get('/api/state').json()['cards'] if r['id']==child)['note']==''
        print('OK: manual pair, scope, duplicate prevention, preserved private note')
        print('OK: upload, inferred retrieval, authorization, confirmation, rejection, restore, edit, pairing and unpairing')
if __name__=='__main__':
    try:test()
    finally:
        if DATA.resolve().parent==ROOT/'tmp' and DATA.name.startswith('test-method-'):shutil.rmtree(DATA,ignore_errors=True)
