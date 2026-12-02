import numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from scipy.spatial import cKDTree
from data import *
from register import rectifiers
R=rectifiers('A')
fig,ax=plt.subplots(1,2,figsize=(22,12))
for j,nm in enumerate(['strips_union','loose']):
    a=resample(hom(R['02'],np.load(f'own_{nm}_02.npy')),0.25,closed=True); b=resample(hom(R['05'],np.load(f'own_{nm}_05.npy')),0.25,closed=True)
    d1,_=cKDTree(b).query(a)
    Aa,ca=poly_area_centroid(a); Ab,cb=poly_area_centroid(b)
    print(nm,'common frame, no alignment: dist 02->05 rms %.2f p95 %.2f max %.2f ; area ratio 05/02 %.4f ; centroid diff'%(np.sqrt((d1**2).mean()),np.percentile(d1,95),d1.max(),abs(Ab/Aa)),np.round(cb-ca,2))
    ax[j].plot(*np.r_[a,a[:1]].T,'b-',lw=0.8,label='02'); ax[j].plot(*np.r_[b,b[:1]].T,'r-',lw=0.8,label='05 via H'); ax[j].set_aspect('equal'); ax[j].invert_yaxis(); ax[j].legend(); ax[j].set_title(nm+' own contours, common bench frame (A)'); ax[j].grid(alpha=0.3)
plt.tight_layout(); plt.savefig('dbg_own_cmp.png',dpi=60)
