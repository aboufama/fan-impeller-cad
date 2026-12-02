import numpy as np, cv2, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from p07_p08_lib import *
for name in ['07','08']:
    d=np.load(O+f'p{name}_straight0.npz'); Ls=d['Ls']; Cs=d['Cs']; offs=d['offs']; s=d['s']
    Lsm=gaussian_filter(Ls,(2,2))       # 1 px along s (0.5px step), 0.5 px across
    g=np.gradient(Lsm,axis=1)/0.25       # dL/do per px
    n=len(s); nch=3; w=n//nch+1
    fig,axs=plt.subplots(3*nch,1,figsize=(20,7.2*nch))
    for k in range(nch):
        sl=slice(k*w,min(n,(k+1)*w+20))
        ext=[s[sl][0],s[sl][-1],offs[-1],offs[0]]
        for j,(A,cm,vmin,vmax,t) in enumerate([(Ls,'gray',20,100,'L*'),(Cs,'viridis',0,50,'chroma'),(g,'RdBu',-12,12,'dL/do')]):
            ax=axs[k*3+j]; ax.imshow(A[sl].T,cmap=cm,vmin=vmin,vmax=vmax,extent=ext,aspect='auto',interpolation='nearest')
            ax.set_yticks(np.arange(-40,41,5)); ax.set_xticks(np.arange(np.ceil(s[sl][0]/10)*10,s[sl][-1],10)); ax.grid(True,lw=0.3,color='y'); ax.set_ylabel(t); ax.tick_params(labelsize=7)
    plt.tight_layout(); plt.savefig(O+f'p{name}_maps0.png',dpi=75); plt.close()
