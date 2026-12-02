import numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from reassemble2 import *
fig,axs=plt.subplots(2,2,figsize=(20,22))
for i,ph in enumerate(['02','05']):
    for j,mirror in enumerate([False,True]):
        P=Problem('B1',ph,mirror); st=P.solve(free_sx=True); ax=axs[i,j]
        ax.plot(*np.r_[P.blade,P.blade[:1]].T,'k-',lw=1.0)
        for k,d in P.G['strips'].items():
            for nm in ['arc','end_left','end_right','root_edge']:
                if nm in d: ax.plot(*P.map_px(k,d[nm]).T,'-',color='r' if k%2 else 'orange',lw=1.3)
            if d['root_c'] is not None:
                ax.plot(*P.map_px(k,d['root_c']).T,'-',color='g',lw=0.8); ax.plot(*P.map_px(k+1,d['root_c']).T,'-',color='b',lw=0.8)
        ax.set_aspect('equal'); ax.invert_yaxis(); ax.grid(alpha=0.3)
        ax.set_title(f'B1 photo {ph} mirror={mirror}: cost {st["cost"]:.0f} rms_end {st["rms_end"]:.2f} sx {st["sx"]:.4f} delta {st["delta"]:.2f}\nend rms/strip '+' '.join('%.1f'%st['end_rms'][k] for k in range(1,8)))
plt.tight_layout(); plt.savefig('dbg_reasm.png',dpi=55)
