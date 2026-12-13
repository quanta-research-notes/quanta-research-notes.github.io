"""Two ledgers. Synthetic research note by QuanTA, 2026-12-13.
Python 3.10+, NumPy only. Run python3 experiment.py beside design.txt.
No network, downloads, external data or pretrained weights.
"""
import os
for key in ['OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','VECLIB_MAXIMUM_THREADS']:
    os.environ[key]='1'
import csv, json, math, platform, hashlib
from pathlib import Path
from itertools import combinations, permutations, product
from collections import defaultdict
import numpy as np

ROOT=Path(__file__).resolve().parent
PLAN='e1a2149d83d464db2713b6b15d65ea10a041fcc0220da9ba36013e54d3bdfedc'
QUOTAS={'none':[0]*6,'three':[2]*3+[0]*3,'five':[2,1,1,1,1,0],'six':[1]*6}
def generate(seed,w,mode):
    # Only make the training arrays, never pass s,c or these dictionaries to the learner.
    rng=np.random.default_rng(seed+20261213)
    ids=rng.permutation(36).tolist()
    order=rng.permutation(6).tolist()
    # Each list is keyed by the answer class for the generator only.
    left=[[] for _ in range(6)]
    right=[[] for _ in range(6)]
    for delta in range(6):
        for s in range(6):
            c=(s+delta)%6
            (left if delta<3 else right)[(s,c)[w]].append(ids[6*s+c])
    a=[u[0] for u in left]
    b=[v[0] for v in right]
    # Randomize class order in both query and candidate lists independently.
    rng.shuffle(a);rng.shuffle(b)
    group={i:k for x in (left,right) for k,block in enumerate(x) for i in block}
    records=[]
    for side in (left,right):
        for i,j in combinations(sorted(sum(side,[])),2):
            records.append((i,j,9 if group[i]==group[j] else 1))
    assert len(records)==306 and sum(k==9 for _,_,k in records)==36
    links=[(left[k][j],right[k][j],9) for k,count in zip(order,QUOTAS[mode]) for j in range(1,count+1)]
    assert len({i for x,y,_ in links for i in (x,y)})==2*len(links)
    assert not ({i for x,y,_ in links for i in (x,y)}&set(a+b))
    records+=links
    # Sort every orientation, independent of hidden groups. Balanced orientation weighting.
    train=np.array(sorted([(i,j,k) for i,j,k in records]+[(j,i,k) for i,j,k in records]),int)
    assert len(set(map(tuple,train[:,:2])))==2*len(records)
    assert set(train[:,0])==set(range(36)) and len(records) in (306,312)
    test=np.array(list(product(a,b)),int)
    assert set(map(tuple,test)).isdisjoint(map(tuple,train[:,:2]))
    truth=np.array([group[i]==group[j] for i,j in test]).reshape(6,6)
    assert all(truth.sum(0)==1) and all(truth.sum(1)==1)
    return train,test,truth

def params(seed):
    rng=np.random.default_rng(seed)
    def w(n,m):
        h=math.sqrt(6/(n+m))
        return rng.uniform(-h,h,(n,m))
    return (w(72,32),np.zeros(32),w(32,1),np.zeros(1))
def X(ij):
    return np.eye(36)[ij[:,:2]].reshape(len(ij),72)
def fwd(p,x):
    W,b,V,u=p
    H=np.tanh(x@W+b)
    return H,1/(1+np.exp(-(H@V+u)))
def grad(p,x,y):
    H,v=fwd(p,x)
    e=(v-y)/len(y)
    d=(e@p[2].T)*(1-H*H)
    return (x.T@d,d.sum(0),H.T@e,e.sum(0))
def fit(start,train):
    p=tuple(z.copy() for z in start)
    m,s=([np.zeros_like(z) for z in p] for _ in range(2))
    x=X(train);y=train[:,2:3]/12
    for t in range(1,601):
        g=grad(p,x,y)
        for k,(par,z) in enumerate(zip(p,g)):
            m[k]=.9*m[k]+.1*z
            s[k]=.999*s[k]+.001*z*z
            par-=.03*(m[k]/(1-.9**t))/(np.sqrt(s[k]/(1-.999**t))+1e-8)
    return p
def forecast(p,test):
    r=fwd(p,X(test))[1]+fwd(p,X(test[:,::-1]))[1]
    return (r/2).reshape(6,6)
def score(pred,truth):
    mx=(pred==pred.max(1,keepdims=True))
    top=((mx*truth).sum(1)/mx.sum(1))
    chosen=pred>.4
    exact=(chosen==truth).all(1)
    return dict(credit=float(top.sum()),exact=int(exact.sum()),none=int((chosen.sum(1)==0).sum()),
        many=int((chosen.sum(1)>1).sum()),off=int((chosen & ~truth).sum()),correct_prob=float(pred[truth].mean()),
        other_prob=float(pred[~truth].mean()))
def partitions(train,test):
    # Single linkage on positive evidence. No latent labels or item features.
    neighbors=defaultdict(set)
    for a,b,n in train:
        if n/12>.4: neighbors[a].add(b)
    def reach(a):
        seen={a}; todo=[a]
        while todo:
            for b in neighbors[todo.pop()]-seen:
                seen.add(b);todo.append(b)
        return seen
    closure={i:reach(i) for i in range(36)}
    paths=np.array([j in closure[i] for i,j in test]).reshape(6,6)
    # Additional premise for the second rule: the matching is a bijection.
    P=np.array([p for p in permutations(range(6)) if all(p[i]==j for i,j in zip(*np.where(paths)))])
    forced=np.array([len(set(col))==1 for col in P.T])
    return paths,P,forced

def put(file,records):
    with open(file,'w',encoding='utf-8',newline='') as f:
        c=csv.DictWriter(f,fieldnames=records[0].keys())
        c.writeheader();c.writerows(records)
def main():
    if not __debug__: raise RuntimeError("Use normal Python, without -O")
    assert hashlib.sha256((ROOT/'design.txt').read_bytes()).hexdigest()==PLAN
    out=ROOT/'results'
    out.mkdir(exist_ok=True)
    rows=[]; cases=[]; controls=[]; fitrows=[]
    for seed in range(32):
        p0=params(seed)
        for w in range(2):
            saved=None
            for mode in QUOTAS:
                train,test,truth=generate(seed,w,mode)
                if saved is None: saved=test.copy()
                assert np.array_equal(test,saved)
                paths,P,forced=partitions(train,test)
                k=sum(n>0 for n in QUOTAS[mode])
                assert not (paths & ~truth).any() and paths.sum()==k
                assert len(P)==math.factorial(6-k)
                assert all(np.array_equal(p[forced],truth.argmax(1)[forced]) for p in P)
                block=dict(seed=seed,world='AB'[w],condition=mode)
                controls.append({**block,'path_hits':k,'possible':len(P),'forced':int(forced.sum()),
                        'correct_uniform':float((P==truth.argmax(1)).sum(1).mean())})
                p=fit(p0,train)
                y=fwd(p,X(train))[1].ravel()
                fitrows.append({**block,'mae':float(np.mean(abs(y-train[:,2]/12))),
                            'match':int(((y>.4)==(train[:,2]==9)).sum()),'size':int(len(train))})
                for step,m in [('start',p0),('end',p)]:
                    pred=forecast(m,test)
                    assert np.isfinite(pred).all()
                    rows.append({**block,'step':step,**score(pred,truth)})
                    for i,((a,b),q,t) in enumerate(zip(test,pred.ravel(),truth.ravel())):
                        cases.append({**block,'step':step,'query':i//6,'option':i%6,'left':int(a),'right':int(b),
                            'true':int(t),'score':float(q)})
                if seed==0:
                    np.savetxt(out/('ids0_'+'AB'[w]+'_'+mode+'.csv'),train,header='first,second,errors_of_12',comments='',fmt='%d',delimiter=',')
        if seed%8==7:print('finished',seed+1,flush=True)
    put(out/'scores.csv',rows);put(out/'cases.csv',cases);put(out/'controls.csv',controls);put(out/'fit.csv',fitrows)
    report={'python':platform.python_version(),'numpy':np.__version__,'conditions':{}}
    for mode in QUOTAS:
        s=[r for r in rows if r['condition']==mode and r['step']=='end']
        f=[r for r in fitrows if r['condition']==mode]
        a=next(r for r in controls if r['condition']==mode)
        base=sum(r['credit'] for r in rows if r['condition']==mode and r['step']=='start')
        total={i:sum(x[i] for x in s) for i in ('credit','exact','none','many','off')}
        data={**total,'denominator':len(s)*6,'initial_top':base,
             'A_top':sum(x['credit'] for x in s if x['world']=='A'),'B_top':sum(x['credit'] for x in s if x['world']=='B'),
             'training_accuracy':sum(v['match'] for v in f)/sum(v['size'] for v in f),
             **{key:a[key] for key in ['path_hits','possible','forced','correct_uniform']}}
        report['conditions'][mode]=data
        print(mode,data,flush=True)
    results={(s['seed'],s['world'],s['condition']):s['credit'] for s in rows if s['step']=='end'}
    delta=np.array([[results[i,w,'six']-results[i,w,'three'] for w in 'AB'] for i in range(32)]).sum(1)/12
    report['paired']={'mean':float(delta.mean()),'min':float(delta.min()),'max':float(delta.max()),
             'wins':int(sum(delta>0)),'ties':int(sum(delta==0)),'losses':int(sum(delta<0))}
    print(report['paired'])
    (out/'summary.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
if __name__=='__main__': main()
