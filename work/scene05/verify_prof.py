from verify_edge import *
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
d=np.load(D+'verify_edge_contour.npz'); B=d['B']; N=d['N']
I=lin_img()
def prof(i,tmax=8,dt=0.25):
    t=np.arange(-tmax,tmax+1e-9,dt)
    X=B[i,0]+t*N[i,0]; Y=B[i,1]+t*N[i,1]
    p=np.stack([map_coordinates(I[:,:,c],[Y,X],order=3) for c in range(3)],-1)
    return t,p
import sys
idxs=[int(a) for a in sys.argv[2:]]
fig,axs=plt.subplots(2,(len(idxs)+1)//2,figsize=(4*((len(idxs)+1)//2),6))
for ax,i in zip(axs.ravel(),idxs):
    t,p=prof(i)
    for c,col in zip(range(3),'bgr'): ax.plot(t,p[:,c],col)
    ax.axvline(0,color='k',lw=0.5); ax.axvline(d['th'][i],color='m',ls='--'); ax.axvline(d['tg'][i],color='c',ls=':')
    ax.set_title('i=%d (%.0f,%.0f) half %+.2f grad %+.2f'%(i,B[i,0],B[i,1],d['th'][i],d['tg'][i]),fontsize=8); ax.grid(alpha=0.3)
plt.tight_layout(); plt.savefig(D+'verify_tiles/'+sys.argv[1],dpi=80)
