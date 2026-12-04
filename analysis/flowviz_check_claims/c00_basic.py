import numpy as np, json
F=np.load('../flowviz/work/field.npz')
for k in F.files: print(k, F[k].shape, F[k].dtype)
C=F['C']; U=F['U']; p=F['p']; V=F['V']
print('cells', len(C), 'volume', V.sum())
print('C bounds', C.min(0), C.max(0))
r=np.hypot(C[:,0],C[:,1])
print('|U| max', np.linalg.norm(U,axis=1).max(), 'p range', p.min(), p.max())
P=np.load('../flowviz/work/patches.npz')
for k in P.files: print(k, P[k].shape, P[k].dtype)
for n in ['rotorBlades','rotorHub','rotorCap','baffleRing','baffleWall']:
    pts=P[n+'_pts']; rr=np.hypot(pts[:,0],pts[:,1])
    print(n,'r',rr.min(),rr.max(),'z',pts[:,2].min(),pts[:,2].max())
