import json, time, sys, os
import run_polars as rp
t=time.time()
J=[j for j in rp.jobs() if j[0]=='A' and j[1]=='base' and j[2]==120]
os.makedirs(rp.OUT, exist_ok=True)
print(rp.work(J[0]), time.time()-t)
p=json.load(open(rp.fname('A','base',120,None)))
pa=json.load(open('../xfoil_a/polars/base/sec_120.json'))
mine={}
for q in p['points']:
    mine.setdefault(q['alpha'],[]).append(q)
theirs={}
for q in pa['points']:
    theirs.setdefault(q['alpha'],[]).append(q)
for a in sorted(set(mine)|set(theirs)):
    m=' '.join('%s:%s:%s'%(q['march'][:2], ('%.4f/%.5f'%(q['cl'],q['cd'])) if q['conv'] else 'FAIL', q['how'][:5]) for q in mine.get(a,[]))
    t_=' '.join('%s:%s'%(q['march'][:6], ('%.4f/%.5f'%(q['cl'],q['cd'])) if q['conv'] else 'FAIL') for q in theirs.get(a,[]))
    print('%6.2f | %-60s | %s'%(a,m,t_))
