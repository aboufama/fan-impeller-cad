import sys, numpy as np, cv2, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from p07_p08_lib import *
def maps(name):
    im,L,C,a,b=load(name)
    c,s=seed_curve(name,0.5,ext=(25,25)); t,n=tangents_normals(c)
    Ls,offs=straighten(L,c,n,40,0.25); Cs,_=straighten(C,c,n,40,0.25)
    La=gaussian_filter1d(Ls,10,axis=0)                 # 5 px along s
    R=np.abs(Ls-gaussian_filter1d(Ls,6,axis=0)); T=gaussian_filter1d(R,12,axis=0)
    Ca=gaussian_filter1d(Cs,6,axis=0)
    return s,offs,Ls,Cs,La,T,Ca,c,n
if __name__=='__main__':
    name=sys.argv[1]; s0,s1=float(sys.argv[2]),float(sys.argv[3])
    s,offs,Ls,Cs,La,T,Ca,c,n=maps(name)
    sel=(s>=s0)&(s<=s1); osel=(offs>=-30)&(offs<=20)
    fig,axs=plt.subplots(4,1,figsize=(16,16))
    ext=[s0,s1,20,-30]
    for ax,(A,cm,v0,v1,tt) in zip(axs,[(Ls,'gray',40,100,'L'),(La,'nipy_spectral',70,100,'L smoothed along s'),(T,'magma',0,6,'texture'),(Ca,'viridis',0,30,'chroma')]):
        ax.imshow(A[sel][:,osel].T,cmap=cm,vmin=v0,vmax=v1,extent=ext,aspect='auto',interpolation='nearest'); ax.set_title(tt)
        ax.set_yticks(np.arange(-30,21,2)); ax.set_xticks(np.arange(np.ceil(s0/10)*10,s1,10)); ax.grid(True,lw=0.3,color='c')
    plt.tight_layout(); plt.savefig(O+f'p{name}_tex_{int(s0)}.png',dpi=65); plt.close()
