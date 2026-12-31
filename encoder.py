"""CPU inference of the local MiniLM BertModel, mean pooling, unit normalization."""
import os,threading,math
os.environ['OPENBLAS_NUM_THREADS']='1'
os.environ['OMP_NUM_THREADS']='1'
os.environ['TOKENIZERS_PARALLELISM']='false'
from core import MODELS
import numpy as np
from threadpoolctl import threadpool_limits
threadpool_limits(limits=1,user_api='blas')
from safetensors.numpy import load_file
from tokenizers import Tokenizer

_lock=threading.RLock()
weights=None
def encode(text,token_ids=None):
    global weights,tok
    with _lock:
        if weights is None:
            tokenizer=Tokenizer.from_file(str(MODELS/'tokenizer.json'))
            # tokenizer.json itself sets max_length=128. Window BEFORE limiting to one model input.
            if hasattr(tokenizer,'no_truncation'):tokenizer.no_truncation()
            else:tokenizer.truncation=None
            tok=tokenizer.compile() if hasattr(tokenizer,'compile') else tokenizer
            weights=load_file(str(MODELS/'model.safetensors'))
        ids=tok.encode(text[:1200]).ids if token_ids is None else token_ids
        if len(ids)>128: ids=ids[:127]+ids[-1:]
        w=weights
        def ln(x,layer):
            centered=x-x.mean(axis=-1,keepdims=True)
            return centered/np.sqrt((centered**2).mean(-1,keepdims=True)+1e-12)*w[layer+'.weight']+w[layer+'.bias']
        def affine(x,s):
            return x@w[s+'.weight'].T+w[s+'.bias']
        n=len(ids)
        x=ln(w['embeddings.word_embeddings.weight'][ids]+w['embeddings.position_embeddings.weight'][:n]+w['embeddings.token_type_embeddings.weight'][0],'embeddings.LayerNorm')
        for i in range(12):
            p=f'encoder.layer.{i}.'
            q,k,v=[affine(x,p+'attention.self.'+t).reshape(n,12,32).transpose(1,0,2) for t in ('query','key','value')]
            a=q@k.transpose(0,2,1)/math.sqrt(32)
            a=np.exp(a-a.max(axis=-1,keepdims=True))
            h=((a/a.sum(axis=-1,keepdims=True))@v).transpose(1,0,2).reshape(n,384)
            x=ln(x+affine(h,p+'attention.output.dense'),p+'attention.output.LayerNorm')
            z=affine(x,p+'intermediate.dense')
            z=.5*z*(1+np.tanh(.79788456*(z+.044715*z**3)))
            x=ln(x+affine(z,p+'output.dense'),p+'output.LayerNorm')
        y=x.mean(axis=0)
        return (y/(np.linalg.norm(y)+1e-9)).astype('float32')
def windows(body,skip=0):
    # Reuse the exact tokenizer so CJK, formulas and code use the same token budget.
    with _lock:
        if weights is None:encode('初始化')
        ids=list(tok.encode(body).ids)
    if len(ids)<=96:return
    tokens=ids[1:-1]
    for i in range(0,len(tokens),102):
        if i//102>=skip:yield encode('',[ids[0],*tokens[i:i+126],ids[-1]])
        if i+126>=len(tokens):break
