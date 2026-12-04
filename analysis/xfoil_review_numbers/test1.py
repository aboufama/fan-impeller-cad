import json, time, sys, os
os.environ['RXF_TMP']=os.path.join(os.path.dirname(os.path.abspath(__file__)),'tmp')
import rxf, numpy as np
A=json.load(open('../xfoil_a/sections_a.json'))['sections']
s=A[120]; xy=list(zip(s['profile_x'],s['profile_y']))
pa=json.load(open('../xfoil_a/polars/base/sec_120.json'))
t=time.time()
pts,why=rxf.run_batch(xy, pa['Re'], [1.0,1.5,2.0,2.5,3.0,3.5,4.0], npanel=220)
print(why, time.time()-t)
for q in pts: print(q)
print('A builder:')
for q in pa['points']:
    if 0.9<q['alpha']<4.1: print(q['alpha'],q['march'],q['conv'],q.get('cl'),q.get('cd'), [ (a['how'],a['conv'],a['iters']) for a in q['attempts']])
