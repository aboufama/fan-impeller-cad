import sys; sys.path.insert(0,'/home/user/fan-cad/work/edges01')
from common import *
import pickle
c = pickle.load(open(OUT+'/cands.pkl','rb'))
for kind in ('edgeL','edgeN','dark','bright'):
    for s in sorted(set(x['scale'] for x in c if x['kind']==kind)):
        xs=[x for x in c if x['kind']==kind and x['scale']==s]
        ln=np.array([len(x['pts']) for x in xs]); st=np.array([x['strength'] for x in xs])
        print(kind,s,len(xs),'len pct',np.percentile(ln,[25,50,75,90,99]),'str pct',np.round(np.percentile(st,[25,50,75,90,99]),2))
        for lmin in (10,15,25):
            for q in (50,75):
                thr=np.percentile(st,q); print('   len>=%d str>=%.2f : %d'%(lmin,thr,((ln>=lmin)&(st>=thr)).sum()))
