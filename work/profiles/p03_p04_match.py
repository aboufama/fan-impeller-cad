"""Windowed landmark matching of the ink pattern (photo 03 pass-2 s  ->  photo 04 pass-2 s). Robust local scale."""
import numpy as np
from scipy.ndimage import gaussian_filter1d
from p03_p04_lib import *
d4=np.load(O+'p04_straight2.npz'); d3=np.load(O+'p03_straight2.npz')
s4=d4['s']; o4=d4['offs']; s3=d3['s']; o3=d3['offs']
p4=d4['SL'][:,(o4>-6.5)&(o4<6.0)].mean(1)
p3=d3['SL'][:,(o3>-5.5)&(o3<5.5)].mean(1)
a0=1.23; sig=3.0
p4b=gaussian_filter1d(p4,sig/0.5*a0)
cent=[];s4c=[]
for c3 in np.arange(50,246,15):
    w=(s3>=c3-30)&(s3<=c3+30)
    best=(-2,0,0)
    for a in np.arange(1.10,1.36,0.01):
        for sh in np.arange(-25,25,0.25):
            q=np.interp(a*(s3[w]-c3)+a0*c3+sh,s4,p4b)
            r=np.corrcoef(q,p3[w])[0,1]
            if r>best[0]: best=(r,sh,a)
    cent.append(c3); s4c.append(a0*c3+best[1])
    print('s3=%5.1f -> s4=%6.1f  corr %.3f  local a=%.2f'%(c3,a0*c3+best[1],best[0],best[2]))
cent=np.array(cent); s4c=np.array(s4c)
A=np.c_[cent,np.ones_like(cent)]; lin=np.linalg.lstsq(A,s4c,rcond=None)[0]
quad=np.polyfit(cent,s4c,2)
print('linear: s4 = %.4f*s3 %+.2f ; residual rms %.2f'%(lin[0],lin[1],np.sqrt(np.mean((A@lin-s4c)**2))))
print('quad coeffs',quad,' residual rms %.2f'%np.sqrt(np.mean((np.polyval(quad,cent)-s4c)**2)))
print('local scale from quad at s3=40,150,260: ',[round(2*quad[0]*x+quad[1],3) for x in (40,150,260)])
np.savez(O+'p03_p04_match.npz',lin=lin,quad=quad,cent=cent,s4c=s4c)
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
fig,ax=plt.subplots(figsize=(12,4))
ax.plot(s3,p3,label='photo 03 (blurred): mean L across the sawn face')
ax.plot(s3,np.interp(np.polyval(quad,s3),s4,p4b),label='photo 04 mapped through the landmark fit and blurred')
ax.plot(cent,np.interp(cent,s3,p3),'k|',ms=12,label='window centres')
ax.legend(); ax.set_xlabel('s along the strip in photo 03 (px)'); ax.set_ylabel('L*'); fig.tight_layout(); fig.savefig(O+'p03_p04_match.png',dpi=80)
