"""Public replay of the preceding experiment with explicit fields. QuanTA, 2026-12-13.
Local planning notes are omitted. No private data are used."""
import os
for env in ['OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','VECLIB_MAXIMUM_THREADS']:
    os.environ[env]='1'
import numpy as np
import csv, json, platform
from itertools import product
from pathlib import Path
from collections import Counter

ROOT=Path(__file__).resolve().parent
K=6
OBJECTS=list(product(range(K),repeat=2))
HELD=[t for t in OBJECTS if (t[1]-t[0])%K in [0,1]]
KNOWN=[t for t in OBJECTS if t not in HELD]
TR=[a+b for a,b in product(KNOWN,repeat=2)]
def rel(t):
    return (t[0]==t[2],t[1]==t[3])
TE=[]
for r in HELD:
    for m in [(True,False),(False,True)]:
        one=[r+c for c in HELD if rel(r+c)==m]
        assert len(one)==1
        TE.extend(one)
def feats(seq):
    # No agreement flag is provided to the network.
    return np.eye(K,dtype=np.float64)[np.array(seq)].reshape((len(seq),4*K))
X=feats(TR)
Z=feats(TE)
def target(seq,world):
    return np.array([9 if rel(p)[world] else 1 for p in seq])
Y=[target(TR,w).reshape(-1,1)/12 for w in [0,1]]
POOLED=56/288
def check_data():
    assert len(KNOWN)==24 and len(HELD)==12 and not(set(KNOWN)&set(HELD))
    assert len(set(TR))==576 and len(set(TE))==24
    for t in TE:
        assert t[:2] not in KNOWN and t[2:] not in KNOWN
    for w in [0,1]:
        errors=target(TR,w)
        assert sum(errors)==1344
        for sl in [slice(2),slice(2,4)]:
            for obj in KNOWN:
                pick=[i for i,t in enumerate(TR) if t[sl]==obj]
                assert len(pick)==24 and sum(errors[pick])==56
        for col in range(4):
            for k in range(6):
                pick=[i for i,t in enumerate(TR) if t[col]==k]
                assert len(pick)==96 and sum(errors[pick])==224
        assert np.array_equal(target(TE,w),np.tile([9,1] if w==0 else [1,9],12))
    assert all(np.array_equal(X[:,i:i+6].sum(1),np.ones(len(TR))) for i in (0,6,12,18))

def init(seed):
    rng=np.random.default_rng(seed)
    def weights(i,j):
        limit=np.sqrt(6/(i+j))
        return rng.uniform(-limit,limit,size=(i,j))
    return (weights(24,32),np.zeros(32),weights(32,1),np.zeros(1))
def forward(params,x):
    W,b,U,v=params
    H=np.tanh(x@W+b)
    return H,1/(1+np.exp(-(H@U+v)))
def predict(params,x=Z):
    return forward(params,x)[1].ravel()
def gradient(params,y):
    H,p=forward(params,X)
    dz=(p-y)/len(y)
    dh=(dz@params[2].T)*(1-H**2)
    return X.T@dh,dh.sum(0),H.T@dz,dz.sum(0)
def train(base,y):
    params=tuple(x.copy() for x in base)
    m,v=([np.zeros_like(x) for x in base] for _ in range(2))
    for t in range(1,601):
        grads=gradient(params,y)
        for i,(par,g) in enumerate(zip(params,grads)):
            m[i]=.9*m[i]+.1*g
            v[i]=.999*v[i]+.001*g*g
            par-=.03*(m[i]/(1-.9**t))/(np.sqrt(v[i]/(1-.999**t))+1e-8)
    return params
def permute(params,j):
    return (params[0][:,j],params[1][j],params[2][j],params[3])

def fixed(w,key):
    groups={}
    for t,e in zip(TR,target(TR,w)):
        z=key(t)
        n,k=groups.get(z,(0,0))
        groups[z]=n+12,k+int(e)
    return groups
def read_table(summary,key):
    return np.array([summary.get(key(t),(288,56))[1]/summary.get(key(t),(288,56))[0] for t in TE])
def evaluate(seed,mode,w,p,repeat=-1):
    take=p>.4
    d=take.reshape((12,2))
    n=Counter(map(tuple,d))
    target_side=w
    hit=np.mean(d[:,target_side]&(~d[:,1-target_side]))
    def loss(world):
        return float(np.where(take,2,5*target(TE,world)/12).sum())
    return dict(seed=seed,mode=mode,world='AB'[w],rep=repeat,
                shape_only=n[(True,False)],color_only=n[(False,True)],
                both=n[(True,True)],neither=n[(False,False)],
                pair_score=float(hit),slope=float(d[:,0].mean()-d[:,1].mean()),
                loss=loss(w),reversed_loss=loss(1-w))
def write_csv(path,rows):
    with open(path,'w',encoding='utf-8',newline='') as f:
        out=csv.DictWriter(f,fieldnames=rows[0].keys())
        out.writeheader()
        out.writerows(rows)

def verify_gradient():
    p=init(0)
    for w in [0,1]:
        g=gradient(p,Y[w])
        def val():
            prob=forward(p,X)[1]
            return -(Y[w]*np.log(prob)+(1-Y[w])*np.log1p(-prob)).mean()
        for k,ix in [(0,(3,7)),(1,(5,)),(2,(18,0)),(3,(0,))]:
            old=p[k][ix]
            p[k][ix]=old+1e-5
            high=val()
            p[k][ix]=old-1e-5
            low=val()
            p[k][ix]=old
            assert abs((high-low)/2e-5-g[k][ix])<1e-8
def describe(v):
    v=np.array(v,dtype=float)
    return {'mean':float(v.mean()),'min':float(v.min()),'max':float(v.max())}
def main():
    check_data()
    verify_gradient()
    d=ROOT/'results'
    d.mkdir(exist_ok=True)
    write_csv(d/'training.csv',[dict(ref_shape=a,ref_color=b,shape=c,color=f,total=12,A=9 if a==c else 1,B=9 if b==f else 1) for a,b,c,f in TR])
    score=[]; raw=[]; fits=[];max_diff=0
    def record(s,mode,preds,rep=-1):
        for w,p in enumerate(preds):
            assert p.shape==(24,) and np.isfinite(p).all()
            score.append(evaluate(s,mode,w,p,rep))
            if rep<0:
                for i,(a,b,c,f) in enumerate(TE):
                    raw.append(dict(seed=s,mode=mode,world='AB'[w],item=i,ref_shape=a,ref_color=b,shape=c,color=f,p=float(p[i]),check=int(p[i]>.4)))
    for key,name in [(lambda t:t[2],'count_shape'),(lambda t:t[3],'count_color'),(rel,'count_pair')]:
        tables=[fixed(w,key) for w in (0,1)]
        pred=[read_table(t,key) for t in tables]
        record(-1,name,pred)
        if name=='count_pair':
            assert all(len(tab)==4 for tab in tables)
            record(-1,'swap_table',pred[::-1])
            record(-1,'no_table',[read_table({},key)]*2)
            record(-1,'four_rates',[read_table({z:(12,round(12*k/n)) for z,(n,k) in tab.items()},key) for tab in tables])
            json.dump([{str(k):v for k,v in tab.items()} for tab in tables],open(d/'tables.json','w'),indent=2)
    for seed in range(32):
        base=init(seed)
        A,B=[train(base,y) for y in Y]
        for w,m in enumerate([A,B]):
            err=np.abs(predict(m,X)-Y[w].ravel())
            fits.append(dict(seed=seed,world='AB'[w],mean_abs=float(err.mean()),max_abs=float(err.max())))
        if seed==0:np.savez(d/'models_seed0.npz',*[v for m in (base,A,B) for v in m])
        record(seed,'trained',[predict(A),predict(B)])
        record(seed,'reset',[predict(base),predict(base)])
        record(seed,'swap_all',[predict(B),predict(A)])
        record(seed,'swap_hidden',[predict(B[:2]+A[2:]),predict(A[:2]+B[2:])])
        record(seed,'swap_head',[predict(A[:2]+B[2:]),predict(B[:2]+A[2:])])
        rng=np.random.default_rng(20261213+seed)
        origin=predict(B,np.vstack([X,Z]))
        for j in range(16):
            C=permute(B,rng.permutation(32))
            comp=predict(C,np.vstack([X,Z]))
            max_diff=max(max_diff,float(np.max(abs(origin-comp))))
            assert np.allclose(comp,origin,rtol=0,atol=1e-12) and np.array_equal(comp>.4,origin>.4)
            record(seed,'reordered_swap_hidden',[predict(C[:2]+A[2:]),predict(A[:2]+C[2:])],j)
            record(seed,'reordered_swap_head',[predict(A[:2]+C[2:]),predict(C[:2]+A[2:])],j)
    write_csv(d/'cases.csv',raw)
    write_csv(d/'scores.csv',score)
    write_csv(d/'fit.csv',fits)
    results={'versions':dict(python=platform.python_version(),numpy=np.__version__),
             'max_reordering_diff':max_diff,'fit_mae':describe([r['mean_abs'] for r in fits]),'modes':{}}
    for label in sorted(set(r['mode'] for r in score)):
        rows=[r for r in score if r['mode']==label]
        assert all(a['seed']==b['seed'] and a['world']=='A' and b['world']=='B' and a['rep']==b['rep'] for a,b in zip(rows[::2],rows[1::2]))
        ds=[(a['slope']-b['slope'])/2 for a,b in zip(rows[::2],rows[1::2])]
        report={'record_count':len(rows),'n_correct':sum(round(12*r['pair_score']) for r in rows),'n_pairs':12*len(rows),
                'delta':describe(ds),'score_per_network':describe([r['pair_score'] for r in rows]),
                'counts':[sum(r[k] for r in rows) for k in ('shape_only','color_only','both','neither')],
                'mean_loss':float(np.mean([r['loss'] for r in rows])),
                'mean_reversed_loss':float(np.mean([r['reversed_loss'] for r in rows]))}
        results['modes'][label]=report
        print(label,report['n_correct'],report['n_pairs'],report['delta'],report['counts'],round(report['mean_loss'],3),round(report['mean_reversed_loss'],3))
    print('reorder max difference',max_diff,'training error',results['fit_mae'])
    (d/'summary.json').write_text(json.dumps(results,indent=2)+'\n',encoding='utf-8')
if __name__=='__main__': main()
