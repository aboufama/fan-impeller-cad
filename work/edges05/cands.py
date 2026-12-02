from lib import *
import pickle
from scipy.spatial import cKDTree
A=pickle.load(open('chains_raw.pkl','rb')); B=pickle.load(open('ridges_raw.pkl','rb'))
def plen(P): return float(np.hypot(*np.diff(P,axis=0).T).sum())
c=[]
base=[p for p in A['L_s1.0'] if plen(p['P'])>=8]
for p in base: c.append(dict(src='E',**p))
tree=cKDTree(np.vstack([p['P'] for p in base]))
def novel(P,thr=1.6,frac=0.5):
    d,_=tree.query(P); return (d>thr).mean()>frac
for p in A['L_s2.0']:
    if plen(p['P'])>=14 and novel(p['P'],2.5): c.append(dict(src='S',**p))
for p in A['N_s1.2']:
    if plen(p['P'])>=14 and novel(p['P']): c.append(dict(src='N',**p))
for k,src in [('valley_s1.2','V'),('ridge_s1.2','R')]:
    for p in B[k]:
        if plen(p['P'])>=10: c.append(dict(src=src,**p))
for i,p in enumerate(c): p['id']=i
from collections import Counter
print(Counter(p['src'] for p in c))
pickle.dump(c,open('cands.pkl','wb'))
