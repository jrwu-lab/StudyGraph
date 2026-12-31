"""Permanent smoke tests for a clean, isolated database. Run with python -B tests.py."""
import os,time,secrets,tempfile
from pathlib import Path
from contextlib import ExitStack
root=Path(__file__).resolve().parent
os.environ['STUDY_DATA']='tmp/test-'+secrets.token_hex(6)
from app import app
from fastapi.testclient import TestClient
from core import DATA
from baseline import recommend
import shutil,io
from PIL import Image,ImageDraw,ImageFont

def check():
    from pipeline import tags
    assert 'IP' not in tags('isBipartite 网络图') and 'IP' not in tags('IIPX + iP{X}')
    assert 'IP' in tags('TCP/IP 分组与 IP 地址')
    assert '内存' not in tags('区间内存在连续函数') and '内存' in tags('虚拟内存分配')
    assert '矛盾' not in tags('函数零点与题意矛盾') and '矛盾' in tags('主要矛盾与次要矛盾')
    H={'X-StudyGraph':'1'}
    def post(client,path,data):
        r=client.post('/api/'+path,json=data,headers=H);assert r.status_code==200,(path,r.text)
        return r.json()
    def state(c):return c.get('/api/state').json()
    def upload(c,name,raw):
        r=c.post('/api/import',files={'file':(name,raw)},headers=H)
        assert r.status_code==200,r.text
        return r.json()
    with TestClient(app) as a:
        b=TestClient(app)
        try:
            for c,name in [(a,'A'),(b,'B')]:
                post(c,'auth/register',{'name':name,'password':secrets.token_urlsafe(20)})
            text='马克思主义基本原理与唯物辩证法的认识论。实践是认识的基础。'.encode()
            first=upload(a,'第一章.txt',text);doc=first['id']
            assert not upload(a,'第一章.txt',text)['new']
            def wait():
                for _ in range(250):
                    s=state(a)
                    if all(d['state']=='ready' for d in s['docs']):return s
                    time.sleep(.2)
                raise TimeoutError('入库超时')
            s=wait()
            assert s['docs'][0]['suggested']=='考研政治'
            k=s['cards'][0]['id']
            post(a,'doc/'+doc+'/classify',{'subject':'马原专题'})
            assert state(a)['docs'][0]['subject']=='马原专题'
            post(a,'card/'+k+'/note',{'note':'私人测试'})
            post(a,'card/'+k+'/wrong',{})
            post(a,'task',{'title':'复习','card':k,'day':s['today']})
            def tasks(c):return c.get('/api/tasks').json()['tasks']
            assert tasks(a)==state(a)['tasks'] and tasks(b)==[]
            future=post(a,'task',{'title':'英语单词','day':'2099-01-15'})['id']
            for _ in range(2):post(a,'task',{'id':future,'done':True})
            assert tasks(a)[-1]['day']=='2099-01-15' and tasks(a)[-1]['done']==1
            post(a,'task',{'id':future,'done':False})
            assert tasks(a)[-1]['done']==0
            post(a,'task',{'id':future,'delete':True})
            assert len(tasks(a))==1
            assert not state(b)['cards']
            assert not post(b,'search',{'q':'认识论'})['hits']
            assert b.get('/api/card/'+k).status_code==404
            token=post(a,'share/create',{'doc':doc})['code']
            post(b,'share/join',{'code':token})
            assert len(state(b)['cards'])==1 and not state(b)['cards'][0]['note']
            assert not state(b)['tasks'] and not state(b)['cards'][0]['wrong']
            assert post(b,'search',{'q':'认识论'})['hits'][0]['id']==k
            post(b,'task',{'title':'共享题复习','card':k,'day':s['today']})
            assert len(tasks(b))==1 and len(tasks(a))==1
            post(a,'share/revoke',{'id':state(a)['invites'][0]['id']})
            assert not state(b)['cards'] and b.get('/api/card/'+k).status_code==404
            assert tasks(b)==[]
            post(a,'card/'+k+'/ok',{})
            assert state(a)['tasks'][0]['done']
            post(a,'card/'+k+'/edit',{'title':'认识论','tags':'政治,马原','body':text.decode()})
            assert state(a)['cards'][0]['edited']
            assert post(a,'ask',{'q':'从未出现的紫色热气球有多少只？'}).get('insufficient')
            im=Image.new('RGB',(860,210),'white');draw=ImageDraw.Draw(im)
            font=ImageFont.truetype('msyh.ttc',40)
            draw.text((40,30),'马克思主义与唯物辩证法',font=font,fill='black')
            draw.text((40,108),'认识论和剩余价值',font=font,fill='black')
            f=io.BytesIO();im.save(f,format='PNG');key=upload(a,'课堂照片.png',f.getvalue())['id']
            s=wait()
            assert s['docs'][-1]['suggested']=='考研政治'
            img=s['cards'][-1]['id']
            assert a.get('/api/image/'+img+'/0').status_code==200
            assert b.get('/api/image/'+img+'/0').status_code==404
            url='/api/rotation/'+img+'/'
            src=a.get('/api/image/'+img+'/0').content
            assert a.post(url+'0',headers=H,json={'turn':45}).status_code==400
            assert a.post(url+'1',headers=H,json={'turn':90}).status_code==404
            assert a.post(url+'0',headers=H,json={'turn':270}).status_code==200
            def turn(who):return who.get('/api/card/'+img).json()['parts'][0]['turns']
            assert turn(a)==[270]
            post(b,'share/join',post(a,'share/create',{'doc':key}))
            assert turn(b)==[0]
            post(b,'rotation/'+img+'/0',{'turn':90})
            assert turn(b)==[90] and turn(a)==[270]
            post(a,'rotation/'+img+'/0',{'turn':0})
            assert turn(a)==[0] and a.get('/api/image/'+img+'/0').content==src
            post(a,'share/revoke',{'id':state(a)['invites'][0]['id']})
            assert b.post(url+'0',headers=H,json={'turn':90}).status_code==404
            post(a,'doc/'+key+'/delete',{})
            assert not (DATA/key).exists()
            # Rotated inline picture in a new Word upload, not the existing fixtures.
            from zipfile import ZipFile
            raw=io.BytesIO()
            sideways=io.BytesIO()
            im.transpose(Image.Transpose.ROTATE_270).save(sideways,format='PNG')
            with ZipFile(raw,'w') as z:
                z.writestr('word/document.xml','<w:document xmlns:w="urn:w" xmlns:p="urn:pic" xmlns:a="urn:a" xmlns:r="urn:r"><w:p><p:pic><p:blipFill><a:blip r:embed="id1"/></p:blipFill><p:spPr><a:xfrm rot="16200000"/></p:spPr></p:pic></w:p></w:document>')
                z.writestr('word/_rels/document.xml.rels','<Relationships><Relationship Id="id1" Target="media/photo.png" Type="urn:r/image"/></Relationships>')
                z.writestr('word/media/photo.png',sideways.getvalue())
            sample=upload(a,'旋转测试.docx',raw.getvalue())['id']
            sample_card=next(r for r in wait()['cards'] if r['doc']==sample)
            part=a.get('/api/card/'+sample_card['id']).json()['parts'][0]
            assert part['baseAngles']==[270] and part['turns']==[0]
            assert '认识论' in part['body'],part['body']
            post(a,'doc/'+sample+'/delete',{})
            print('PASS: per-user rotation, reset, source preservation, rotated Word OCR')
            long_text=' '.join(['计算机网络中的分组交换与传输层。']*31)+'尾部证据：琥珀色星云的观测记录。'
            upload(a,'长文.txt',long_text.encode())
            s=wait()
            hit=post(a,'search',{'q':'琥珀色星云'})['hits'][0]
            assert hit['windows']>=3 and '琥珀色星云' in hit['quote']
            assert post(a,'search',{'q':'琥珀色星云','doc':doc})['hits']==[]
            assert post(b,'search',{'q':'琥珀色星云'})['hits']==[]
            assert post(b,'ask',{'q':'琥珀色星云'}).get('insufficient')
            print('Long-text and scope checks passed')
            print('OK  two accounts, upload, duplicate, classification, private records, invitation, revocation, feedback, edit, refusal, OCR, image access, delete')
        finally:b.close()

if __name__=='__main__':
    try:check()
    finally:
        if DATA.resolve().parent==root/'tmp' and DATA.name.startswith('test-'):
            shutil.rmtree(DATA,ignore_errors=True)
