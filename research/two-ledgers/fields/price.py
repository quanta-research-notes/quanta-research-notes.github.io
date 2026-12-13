"""Post hoc diagnostic on saved probabilities. Standard-library only."""
import csv,json,math
from statistics import mean
from pathlib import Path
from collections import defaultdict,Counter
root=Path(__file__).resolve().parent/'results'
def data(filename):
    with open(root/filename,encoding='utf-8') as f:return list(csv.DictReader(f))
base=data('training.csv')
def match(row):return (row['shape']==row['ref_shape'],row['color']==row['ref_color'])
tables={}
bits={}
for side in ['A','B']:
    counts=defaultdict(lambda:[0,0])
    for row in base:
        k=match(row)
        counts[k][0]+=int(row[side])
        counts[k][1]+=int(row['total'])
    tables[side]={k:n/d for k,(n,d) in counts.items()}
    bits[side]=int(tables[side][(True,False)]<tables[side][(False,True)])
    for k,v in tables[side].items():
        assert v==(9/12 if k[bits[side]] else 1/12)
all_rows=data('cases.csv')
cases=[r for r in all_rows if r['mode']=='trained']
assert len(cases)==1536
maps={ (r['world'],r['item']):float(r['p']) for r in all_rows if r['mode']=='count_pair'}
obs=[]
for row in cases:
    side=row['world']; k=match(row)
    p=float(row['p'])
    q=tables[side][k]
    assert q==(9/12 if k[bits[side]] else 1/12)==maps[side,row['item']]
    obs.append((p,q))
assert len(obs)==1536 and all((p>.4)==(q>.4) for p,q in obs)
def summarize(pairs):
    delta=[abs(p-q) for p,q in pairs]
    return {'n':len(delta),'continuous_uniform_disagreement':mean(delta),
            'continuous_uniform_excess_loss':2.5*mean(v*v for v in delta),
            'p_range':[min(p for p,q in pairs),max(p for p,q in pairs)]}
summary={'all':summarize(obs),'high':summarize([(p,q) for p,q in obs if q>.4]),
         'low':summarize([(p,q) for p,q in obs if q<.4]),'bits':bits}
with open(root/'prices.csv','w',encoding='utf-8',newline='') as out:
    writer=csv.writer(out)
    writer.writerow(['cost','different','nn_only','table_only','ties_in_table','models_with_any_difference','mean_excess_loss'])
    for cents in range(501):
        c=cents/100
        diff=[(int(5*p>c)-int(5*q>c)) for p,q in obs]
        extra=mean([abs(5*q-c)*abs(d) for (p,q),d in zip(obs,diff)])
        row=[format(c,'.2f'),len(obs)-diff.count(0),diff.count(1),diff.count(-1),sum(5*q==c for _,q in obs),
             len({(r['world'],r['seed']) for r,d in zip(cases,diff) if d}),extra]
        writer.writerow(row)
        if cents in (50,200,350):print(row)
print(summary)
(root/'price_summary.json').write_text(json.dumps(summary,indent=2)+'\n',encoding='utf-8')
