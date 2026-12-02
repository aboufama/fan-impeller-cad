"""Photo 04: final trace of the sawn-edge band. Produces p04_trace.npz (curve data in full-res px)."""
import cv2, numpy as np, json
from scipy.ndimage import percentile_filter, median_filter
from p03_p04_lib import *
im,L,C,a,b=load('04')
d=np.load(O+'p04_straight2.npz'); SL=d['SL']; SC=d['SC']; offs=d['offs']; s=d['s']; c=d['c']; n=d['n']
e=np.load(O+'p04_edges4.npz'); top=e['top']; bi=e['bot_in']; bo=e['bot_out']; silB=e['silB']; silT=e['silT']
# ---- ends of the band along s (centre region of the band, p85 across offsets -6..+5)
core=np.percentile(SL[:,(offs>-6)&(offs<5)],85,axis=1)
core_s=np.convolve(core,np.ones(5)/5,mode='same')
bg_end=np.median(core[(s>345)&(s<360)]); pl=np.median(core[(s>250)&(s<325)])
k_end=np.nonzero((s>320)&(core_s>0.5*(bg_end+pl)))[0].max()
s_free=s[k_end]
print('free end s (centre region half-level)',s_free,'bg',bg_end,'plateau',pl)
# top edge end: where top edge detection departs (top>-5)
# finger side: top edge emerges from the finger where top stabilises
k_f=np.nonzero((s<60)&(np.abs(top+7.8)>1.0))[0].max()+1
s_fing_full=s[k_f]
print('finger: top edge clean from s=',s_fing_full)
# ---- top edge spline (robust) over fully visible range
ok=(s>=s_fing_full+1)&(s<=s_free-9)&np.isfinite(top)
w0=np.where(s<50,0.3,1.0)     # next to the finger an ink cluster touches the edge: down-weight
knots=[100.,170.,240.]          # ~70 px knot spacing: follows the edge to ~0.2 px without chasing speck noise
spl_top,sig_top=robust_lsq_spline(s[ok],top[ok],knots,w0=w0[ok])
res=top[ok]-spl_top(s[ok])
for a_ in range(35,325,20):
    w_=ok&(s>=a_)&(s<a_+20); print('   s %3d-%3d median top-edge residual %+.2f'%(a_,a_+20,np.median((top-spl_top(s))[w_])))
print('top-edge residual rms %.3f px, MAD-sigma %.3f, max %.2f'%(np.sqrt(np.mean(res**2)),1.4826*np.median(np.abs(res)),np.abs(res).max()))
# ---- thickness: robust estimate from clean stretches (inside-out and outside-in agree)
okT=np.isfinite(bi)&np.isfinite(bo)&(np.abs(bi-bo)<0.8)&(s>60)&(s<s_free-8)&np.isfinite(top)
T=0.5*(bi+bo)-top
T1=T[okT&(s<225)]; T2=T[okT&(s>=225)]
T1=T1[(T1>11)&(T1<21)]; T2=T2[(T2>11)&(T2<23)]
print('white-face thickness s<225: median %.2f IQR %.2f-%.2f n=%d ; s>=225: median %.2f IQR %.2f-%.2f n=%d'%(np.median(T1),*np.percentile(T1,[25,75]),len(T1),np.median(T2),*np.percentile(T2,[25,75]),len(T2)))
sil=(silB-silT); print('chroma silhouette thickness median (60..330): %.2f'%np.nanmedian(sil[(s>60)&(s<330)]))
gray=(silB-0.5)-(0.5*(bi+bo))   # chroma edge is ~0.5px outside luminance edge
print('gray band width median s 70-170: %.2f ; 170-230: %.2f'%(np.nanmedian(gray[okT&(s>70)&(s<170)]),np.nanmedian(gray[okT&(s>=170)&(s<230)])))
T_body=float(np.median(T1))
# ---- curves in full-res px
ss=np.arange(s_fing_full,s_free+1e-6,0.5)
ci=np.c_[np.interp(ss,s,c[:,0]),np.interp(ss,s,c[:,1])]
ni=np.c_[np.interp(ss,s,n[:,0]),np.interp(ss,s,n[:,1])]; ni/=np.linalg.norm(ni,axis=1)[:,None]
tclip=np.clip(ss,s_fing_full+1,s_free-9)
o_top=spl_top(tclip)
upper=ci+o_top[:,None]*ni                       # upper-right (clean) boundary
center=ci+(o_top+T_body/2)[:,None]*ni
lower=ci+(o_top+T_body)[:,None]*ni              # lower-left boundary of the solid sawn face (constant-thickness model)
# measured lower boundary of white (incl. burr): robust smooth of min(bi,bo)-ish
lw=np.where(np.isfinite(bi)&np.isfinite(bo)&(np.abs(bi-bo)<0.8),0.5*(bi+bo),np.nan)
okl=np.isfinite(lw)&(s>55)&(s<s_free-6)&(lw-top>11)
spl_low=robust_spline(s[okl],lw[okl],s_factor=0.6)
o_low=spl_low(np.clip(ss,60,s_free-8))
lower_meas=ci+o_low[:,None]*ni
okg=np.isfinite(silB)&(s>40)&(s<s_free-4)
spl_sil=robust_spline(s[okg],silB[okg]-0.5,s_factor=0.8)
sil_low=ci+spl_sil(np.clip(ss,45,s_free-5))[:,None]*ni
thick_meas=o_low-o_top
np.savez(O+'p04_trace.npz',ss=ss,upper=upper,center=center,lower=lower,lower_meas=lower_meas,sil_low=sil_low,thick_meas=thick_meas,T_body=T_body,
         s_free=s_free,s_fing_full=s_fing_full,o_top=o_top,ni=ni,sig_top=sig_top,ci=ci)
print('T_body',T_body,'thick_meas at s=80,150,220,280,320:',np.interp([80,150,220,280,320],ss,thick_meas).round(2))
print('center start (finger side)',center[0],'end (free)',center[-1],'arc length',ss[-1]-ss[0])
