import sys
from verify_common import *
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
tag=sys.argv[1]; idxs=[int(x) for x in sys.argv[2:]]
prof=np.load(D+'verify_prof_%s.npy'%tag); res=np.load(D+'verify_edge_%s.npy'%tag)
offs=np.arange(-10,10+1e-9,0.25)
fig,ax=plt.subplots(2,(len(idxs)+1)//2,figsize=(4.2*((len(idxs)+1)//2),7))
for a,i in zip(ax.ravel(),idxs):
    p=prof[np.arange(i-2,i+3)%len(prof)].mean(0)
    for k,col in enumerate('rgb'): a.plot(offs,p[:,k],col)
    a.axvline(0,color='k',lw=0.8); a.axvline(res[i,0],color='g',ls='--'); a.axvline(res[i,1],color='b',ls=':')
    a.set_title('idx %d  half %.2f grad %.2f'%(i,res[i,0],res[i,1]),fontsize=9); a.grid(True); a.set_xlim(-10,10); a.set_ylim(0,1)
    a.set_xticks(range(-10,11,2))
plt.tight_layout(); plt.savefig(D+'verify_tiles/prof_%s.png'%('_'.join(map(str,idxs[:3]))),dpi=70)
