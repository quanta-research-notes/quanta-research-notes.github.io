"""Check scoring from the saved rows without importing the trainer.
The subgroups, joint counts, transitions and individual example are exploratory.
"""
from pathlib import Path
from collections import defaultdict,Counter
import csv, itertools, json, math
if not __debug__: raise RuntimeError('Please omit -O')
base=Path(__file__).resolve().parent/'results'
def read(file):
    with (base/(file+'.csv')).open(newline='') as f:
        return list(csv.DictReader(f))
def key(r): return int(r['seed']),r['world'],r['condition']
groups=defaultdict(list)
for r in read('cases'):
    groups[key(r)+(r['step'],int(r['query']))].append(r)
modes={'none':0,'three':3,'five':5,'six':6}
assert len(groups)==32*2*4*2*6
summary=json.loads((base/'summary.json').read_text())
scores={key(r)+(r['step'],):r for r in read('scores')}
controls={key(r):r for r in read('controls')}
fit={key(r):r for r in read('fit')}
assert len(scores)==512 and len(controls)==len(fit)==256
blocks=defaultdict(Counter)
out=defaultdict(Counter)
observed={}
allrows={}
starts={}
for seed,w,mode in itertools.product(range(32),'AB',modes):
    b=seed,w,mode
    cov=modes[mode]
    assert int(fit[b]['size'])==int(fit[b]['match'])==(612 if cov==0 else 624)
    assert list(map(int,(controls[b][k] for k in ['path_hits','possible','forced'])))==[cov,math.factorial(6-cov),6 if cov>=5 else cov]
    assert float(controls[b]['correct_uniform'])==min(cov+1,6)
    for t in ['start','end']:
        per=Counter()
        for q in range(6):
            rows=sorted(groups[b+(t,q)],key=lambda r:int(r['option']))
            assert [int(r['option']) for r in rows]==list(range(6))
            assert len(set(r['left'] for r in rows))==1 and len(set(r['right'] for r in rows))==6
            truth=[int(r['true']) for r in rows]
            assert sum(truth)==1
            i=truth.index(1)
            p=[float(r['score']) for r in rows]
            assert all(0<x<1 for x in p) and p.count(max(p))==1
            labels=[(r['left'],r['right'],r['true']) for r in rows]
            assert observed.setdefault((seed,w,q),labels)==labels
            if t=='start': assert starts.setdefault((seed,w,q),p)==p
            top=p[i]==max(p)
            chosen=[j for j,x in enumerate(p) if x>.4]
            good=chosen==[i]
            assert not good or top
            per.update(credit=int(top),exact=int(good),none=int(not chosen),many=int(len(chosen)>1),off=len(set(chosen)-{i}))
            if t=='end':
                label='only' if good else 'top_blank' if top and not chosen else 'top_many' if top else 'miss'
                out[mode][label]+=1
                allrows[seed,w,mode,q]=(label,p,i)
        for k,x in per.items():
            assert float(scores[b+(t,)][k])==x
        if t=='end':
            blocks[mode].update(per)
            blocks[mode][w+'_top']+=per['credit']
        else: blocks[mode]['initial_top']+=per['credit']
for mode in modes:
    saved=summary['conditions'][mode]
    assert all(saved[k]==v for k,v in blocks[mode].items())
    assert saved['denominator']==sum(out[mode].values())==384
    print(mode,dict(out[mode]),dict(blocks[mode]))
deltas=[]; trans=Counter(); examples=[]
for seed in range(32):
    n=0
    for w,q in itertools.product('AB',range(6)):
        u,p,i=allrows[seed,w,'three',q]
        v,z,j=allrows[seed,w,'six',q]
        assert i==j
        n+=(v!='miss')-(u!='miss')
        trans[u+' to '+v]+=1
        if (u,v)==('only','top_blank'):
            examples.append(dict(seed=seed,world=w,query=q,truth=i,three=p,six=z))
    deltas.append(n/12)
pa=summary['paired']
assert [min(deltas),max(deltas),sum(deltas)/32]==[pa['min'],pa['max'],pa['mean']]
assert [sum(x>0 for x in deltas),deltas.count(0),sum(x<0 for x in deltas)]==[pa['wins'],pa['ties'],pa['losses']]
print('paired transitions',dict(trans))
print('first example from only to top_blank',examples[0])
for w,m in itertools.product('AB',modes):
    pairs={(r['first'],r['second']):int(r['errors_of_12']) for r in read('ids0_'+w+'_'+m)}
    assert len(pairs)==(612 if m=='none' else 624)
    assert all(i!=j and pairs[j,i]==v for (i,j),v in pairs.items())
    assert all((i,j) not in pairs for q in range(6) for i,j,_ in observed[0,w,q])
    assert sum(v==9 for v in pairs.values())==(72 if m=='none' else 84)
print('PASS. All 18,432 saved scores checked. Training rows checked from CSV for seed 0.')
