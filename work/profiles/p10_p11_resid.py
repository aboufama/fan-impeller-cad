import sys; sys.path.insert(0,'/home/user/fan-cad/work/profiles')
from p10_p11_lib import *
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
fig,ax=plt.subplots(2,1,figsize=(16,7))
for k,name in enumerate(['10','11']):
    z=np.load(O+f'p{name}_trace.npz'); s=z['s']; use=z['used']
    r=(z['up']-z['up_s'])
    ax[k].plot(s[use],r[use],'k.',ms=2); ax[k].plot(s[use],ndi.uniform_filter1d(r[use],20),'r'); ax[k].set_ylim(-4,4); ax[k].grid(alpha=.3); ax[k].set_title(f'photo {name}: raw upper edge minus fitted (px, + = toward burr side) vs station from fingers')
    ax[k].set_xticks(np.arange(0,470,20))
    rs=ndi.uniform_filter1d(r[use],20); i=np.argmax(np.abs(rs)); print(name,'max smoothed resid',round(float(rs[i]),2),'at station',s[use][i])
plt.tight_layout(); plt.savefig(O+'p10_p11_resid.png',dpi=60)
