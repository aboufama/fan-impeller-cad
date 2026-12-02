import sys, numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from p07_p08_texmaps import maps
from p07_p08_lib import O
name=sys.argv[1]; stations=[float(x) for x in sys.argv[2:]]
s,offs,Ls,Cs,La,T,Ca,c,n=maps(name)
fig,axs=plt.subplots(2,(len(stations)+1)//2,figsize=(5*((len(stations)+1)//2),9)); axs=axs.ravel()
for ax,s0 in zip(axs,stations):
    i=np.argmin(np.abs(s-s0)); sel=(offs>=-32)&(offs<=22)
    ax.plot(offs[sel],La[i][sel],'k',label='L (5px along-s smooth)'); ax.plot(offs[sel],np.median(Ls[i-8:i+9],0)[sel],'gray',lw=0.8)
    ax.plot(offs[sel],60+Ca[i][sel],'r',label='60+chroma'); ax.plot(offs[sel],60+4*T[i][sel],'b',label='60+4*texture')
    ax.set_ylim(55,102); ax.set_title(f's={s0}'); ax.set_xticks(np.arange(-32,23,2)); ax.grid(True); ax.tick_params(labelsize=6)
axs[0].legend(fontsize=7)
plt.tight_layout(); plt.savefig(O+f'p{name}_prof2.png',dpi=60)
