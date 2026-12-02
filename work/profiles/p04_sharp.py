"""Edge sharpness of the clean (upper-right) boundary along the strip in photo 04 -> depth-of-field / tilt sanity check."""
import numpy as np
from scipy.optimize import curve_fit
from scipy.special import erf
from p03_p04_lib import *
d=np.load(O+'p04_straight2.npz'); SL=d['SL']; offs=d['offs']; s=d['s']
e=np.load(O+'p04_edges4.npz'); top=e['top']
def f(x,x0,sig,lo,hi): return lo+(hi-lo)*0.5*(1+erf((x-x0)/(np.sqrt(2)*sig)))
out=[]
for s0 in range(45,330,15):
    w=(s>=s0-7.5)&(s<s0+7.5)&np.isfinite(top)
    # align rows on the detected edge, keep the brighter rows (no ink at the edge)
    rows=[]
    for k in np.nonzero(w)[0]:
        x=offs-top[k]; rows.append(np.interp(np.arange(-6,6.01,0.25),x,SL[k]))
    rows=np.array(rows); br=rows[:,-12:].mean(1); rows=rows[br>=np.percentile(br,50)]
    prof=rows.mean(0); x=np.arange(-6,6.01,0.25)
    sel=(x>-5)&(x<3)
    try:
        p,_=curve_fit(f,x[sel],prof[sel],p0=[0,0.8,prof[0],prof[sel].max()])
        out.append((s0,abs(p[1]),p[0])); print('s=%3d  edge sigma %.2f px  (x0 %.2f)  lo %.0f hi %.0f'%(s0,abs(p[1]),p[0],p[2],p[3]))
    except Exception as ex: print(s0,'fit failed',ex)
out=np.array(out); print('sigma first third %.2f, middle %.2f, last third %.2f'%(out[:6,1].mean(),out[6:12,1].mean(),out[12:,1].mean()))
np.save(O+'p04_edge_sigma.npy',out)
