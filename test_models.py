"""Offline provider contract tests with isolated accounts, DPAPI and fake HTTPS responses."""
import os,secrets,shutil,time
os.environ['STUDY_DATA']='tmp/model-test-'+secrets.token_hex(5)
from app import app
from core import conn,DATA,ROOT,getdoc,init
from fastapi.testclient import TestClient
from unittest.mock import patch
import cloud_models as cm
from fastapi import HTTPException
import httpx

headers={'X-StudyGraph':'1'}
def post(c,path,status=200,**data):
    res=c.post('/api/'+path,json=data,headers=headers)
    assert res.status_code==status,(path,res.status_code)
    assert 'dummy-private-' not in res.text
    return res.json()
def test():
    with TestClient(app) as a,TestClient(app) as b:
        assert a.get('/api/models').status_code==401
        for c,n in [(a,'owner'),(b,'reader')]:
            post(c,'auth/register',name=n,password=secrets.token_urlsafe(18))
        assert a.get('/api/models').json()['active']=='local'
        post(a,'models/unlisted/verify',400)
        post(a,'models/deepseek/select',409)
        post(a,'models/qwen/verify',400,key='x')
        post(a,'models/qwen/verify',400,model='https://example.org')
        fake=secrets.token_hex(16)
        secret='dummy-private-'+fake
        calls=[]
        def transport(self,url,json,headers):
            assert headers['Authorization']=='Bearer '+secret
            calls.append((url,json))
            return httpx.Response(200,json={'choices':[{'message':{'content':'ok'}}]})
        with patch.object(cm.httpx.Client,'post',transport):
            for p,v in cm.PROVIDERS.items():
                path='models/'+p
                r=post(a,path+'/verify',key=secret)
                assert r['active']==p and calls[-1][0]==v.endpoint and calls[-1][1]['model']==v.model
                post(b,path+'/select',409)
                assert not any(x['configured'] for x in b.get('/api/models').json()['items'][1:])
                q=dict(q='测试',general=True,provider=p)
                n=len(calls)
                preview=post(a,'ask',**q)
                assert len(calls)==n and preview['preview'] and preview['content']=='测试'
                assert post(a,'ask',approval='changed',**q)['preview'] and len(calls)==n
                assert post(a,'ask',approval=preview['approval'],**q)['answer']=='ok'
                assert calls[-1][1]['messages'][1]['content']=='测试'
                assert 'dummy-private-' not in a.get('/api/state').text
                with conn() as db:
                    row=db.execute('select * from model_keys where provider=?',(p,)).fetchone()
                    assert secret.encode() not in row['secret']
                    assert cm.protect(row['user'],p,row['secret'],True)==secret.encode()
                    try:cm.protect(row['user']+1,p,row['secret'],True)
                    except HTTPException:pass
                    else:raise AssertionError('wrong user')
            post(a,'models/doubao/verify',model='ep-test-123')
            assert calls[-1][1]['model']=='ep-test-123'
            init();cm.init_models()
            assert a.get('/api/models').json()['active']=='doubao'
            post(a,'models/doubao/remove')
            assert a.get('/api/models').json()['active']=='local'
            post(a,'models/qwen/select')
            doc=a.post('/api/import',headers=headers,files={'file':('习题.md','求直线在平面上的投影方程。\n\n解法：利用方向向量和法向量。'.encode('utf8'))}).json()['id']
            for i in range(300):
                if getdoc(doc)['state']=='ready':break
                time.sleep(.1)
            card=a.get('/api/state').json()['cards'][0]
            post(a,'card/'+card['id']+'/note',note='保密批注')
            q=dict(q='方向向量',provider='qwen')
            prev=post(a,'ask',**q)
            assert '保密批注' not in prev['content'] and '投影方程' in prev['content']
            result=post(a,'ask',approval=prev['approval'],**q)
            assert len(result['refs'])==2 and not result['insufficient']
            assert calls[-1][1]['messages'][1]['content']==prev['content']
            post(b,'share/join',code=post(a,'share/create',doc=doc)['code'])
            post(b,'models/qwen/verify',key=secret)
            post(b,'ask',403,**q)
            post(b,'models/qwen/remove')
            assert post(a,'ask',q='火星基地的气温是多少',provider='qwen')['insufficient']
            with patch.object(cm.httpx.Client,'post',return_value=httpx.Response(401,text=secret)):
                post(a,'models/qwen/verify',424,key=secret)
                assert a.get('/api/models').json()['active']=='qwen'
                post(a,'ask',424,approval=prev['approval'],**q)
                assert a.get('/api/models').json()['active']=='local'
                post(a,'models/qwen/select',409)
            post(a,'models/qwen/verify')
            post(a,'models/local/select')
            with patch('app.local_llm.generate',return_value='local'):
                assert post(a,'ask',q='问',general=True)['answer']=='local'
            print('PASS: 3 providers, endpoint ID, DPAPI, account isolation, preview, RAG, note exclusion, shared scope, invalidation and local selection')
if __name__=='__main__':
    try:test()
    finally:
        if DATA.resolve().parent==ROOT/'tmp' and DATA.name.startswith('model-test-'):shutil.rmtree(DATA)
