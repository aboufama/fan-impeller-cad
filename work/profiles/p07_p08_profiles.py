import numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from p07_p08_lib import *
for name in ['07','08']:
    d=np.load(O+f'p{name}_straight0.npz'); Ls=d['Ls']; Cs=d['Cs']; offs=d['offs']; s=d['s']
    st=np.arange(0,s[-1]-20,40)
    fig,axs=plt.subplots(3,5,figsize=(22,11)); axs=axs.ravel()
    for k,s0 in enumerate(st[:15]):
        sel=(s>=s0)&(s<s0+20)
        ax=axs[k]
        ax.plot(offs,np.median(Ls[sel],0),'k',label='L med'); ax.plot(offs,np.percentile(Ls[sel],15,axis=0),'k:',lw=0.8); ax.plot(offs,np.percentile(Ls[sel],85,axis=0),'k:',lw=0.8)
        ax.plot(offs,2*np.median(Cs[sel],0),'r',label='2*C med')
        ax.set_title(f's={s0:.0f}..{s0+20:.0f}'); ax.grid(True); ax.set_xticks(np.arange(-40,41,5)); ax.tick_params(labelsize=6)
    plt.tight_layout(); plt.savefig(O+f'p{name}_profiles0.png',dpi=60); plt.close()
