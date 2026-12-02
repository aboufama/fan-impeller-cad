import numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from data import *
from strips_geom import strip_sides
from register import rectifiers
R=rectifiers('A'); S2,_=strip_sides('02'); S5,_=strip_sides('05')
fig,ax=plt.subplots(1,1,figsize=(16,16))
cols=plt.cm.tab10(np.arange(7))
for k in range(1,8):
    a=hom(R['02'],S2[k]['contour']); b=hom(R['05'],S5[k]['contour'])
    ax.plot(*np.r_[a,a[:1]].T,'-',color='b',lw=0.9); ax.plot(*np.r_[b,b[:1]].T,'-',color='r',lw=0.9)
    # extents along the strip axis
    def ext(p):
        c=p.mean(0); u,s,vt=np.linalg.svd(p-c); d=vt[0]; t=(p-c)@d; return t.max()-t.min()
    print(k,'extent along own axis: 02 %.1f  05 %.1f  ratio 05/02 %.4f'%(ext(a),ext(b),ext(b)/ext(a)))
ax.set_aspect('equal'); ax.invert_yaxis(); ax.set_title('strips in common bench frame (A): blue=02, red=05 via H'); ax.grid(alpha=0.3)
plt.tight_layout(); plt.savefig('dbg_strips_cmp.png',dpi=65)
