"""Offline checks. Run with python -B test_pairing.py."""
import pairing,json
from study import joins,adjacent

def part(i,body,images=1):
    return dict(doc='word',loc=f'第 {i} 段',pos=i,body=body,section='',imgs=json.dumps(['img']*images))
def test():
    blocks={1:(1,2,3)}
    def join(x,y,b=blocks):
        a,r=part(1,x),part(2,y)
        return bool(pairing.reason([a],r,b,joins(a,r)))
    assert join('则 V 的一组规范正交基为','11.【答案】【解析】由题设可得',{})
    assert join('设三阶矩阵 A，求迹','5.【答案】3【解析】代入特征向量')
    assert join('5.设 A 非奇异','5.【解析】由题可知')
    assert not join('6.设 A 非奇异','5.【解析】由题可知')
    assert join('设 A 不可逆，求特征值','A(α+β)=α+β 第四步：化为对角矩阵')
    assert not join('设 A 不可逆，求特征值','A(α+β)=α+β 第四步：化为对角矩阵',{})
    assert not join('设矩阵 A，求其秩','2.设函数 f(x)，求导数')
    assert not join('定义：指数分布','2.【解析】由题可知')
    assert not adjacent(part(1,''),dict(part(2,''),doc='other'))
    assert not adjacent(part(1,''),dict(part(2,''),loc='第 3 段'))
    assert not pairing.reason([part(1,'3.求导数'),part(2,'3.【答案】')],part(3,'4.【解析】'),blocks,False)
    assert pairing.incomplete([part(1,'设 A'),part(2,'Aα=β 第四步')])
    assert not pairing.incomplete([part(1,'设 A 第一步'),part(2,'第三步')])
    def boundary(*args):
        return pairing.image_boundary(part(1,''.join('【第 1 段 · OCR】'+x for x in args),len(args)),blocks)
    assert boundary('设 A 可逆，求秩','答案：满秩')==1
    assert boundary('求下列各项 (A)(B)','(C)(D)','@分析')==2
    assert boundary('设 A 可逆，求秩','2.设三阶矩阵 A，求特征值')==0
    assert boundary('基础公式汇总','第一步：计算')==0
    assert boundary('','第一步：建模','第二步：计算')==1
    print('OK: 18 pairing, evidence, isolation and image checks')
if __name__=='__main__':test()
