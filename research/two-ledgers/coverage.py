"""Exploratory partition of paired questions by the number of links in their group."""
from experiment import generate, partitions, ROOT
import csv
from collections import Counter,defaultdict
with (ROOT/'results'/'cases.csv').open() as f:
    rows=defaultdict(list)
    for r in csv.DictReader(f):
        if r['step']=='end':
            rows[int(r['seed']),r['world'],r['condition'],int(r['query'])].append(r)
result=defaultdict(Counter)
for seed in range(32):
    for w in (0,1):
        for mode in ['three','six','five']:
            train,test,truth=generate(seed,w,mode)
            linked=partitions(train,test)[0].any(axis=1)
            if mode=='three': original=linked
            for q in range(6):
                cases=rows[seed,'AB'[w],mode,q]
                assert [(int(a['left']),int(a['right'])) for a in cases]==list(map(tuple,test[6*q:6*q+6]))
                i=truth[q].argmax()
                assert int(cases[i]['true'])==1
                p=[float(a['score']) for a in cases]
                if mode=='five': group='5-linked' if linked[q] else '5-by-elimination'
                else: group='2->1' if original[q] else '0->1'
                if mode=='six': assert linked[q]
                result[group,mode].update(n=1,top=int(p[i]==max(p)),only=int([j for j,x in enumerate(p) if x>.4]==[i]),topblank=int(p[i]==max(p) and max(p)<=.4))
for key,v in sorted(result.items()): print(*key,dict(v))
