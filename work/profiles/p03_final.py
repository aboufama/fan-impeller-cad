"""Photo 03 (strip out of focus): upper-right edge by luminance half-level (chroma half-level next to the finger), centre = top + T/2 with the
sawn-face thickness T transferred from photo 04 through the ink-pattern landmark match (local scale). Produces p03_trace.npz."""
import cv2, numpy as np
from p03_p04_lib import *
d=np.load(O+'p03_straight2.npz'); SL=d['SL']; SC=d['SC']; offs=d['offs']; s=d['s']; c=d['c']; n=d['n']
topL=d['topL']; topC=d['topC']; botC=d['botC']; cmin=d['cmin']
m=np.load(O+'p03_p04_match.npz'); quad=m['quad']
t4=np.load(O+'p04_trace.npz'); T04=float(t4['T_body']); s4_f=float(t4['s_fing_full']); s4_e=float(t4['s_free'])
s4_of=lambda s3: np.polyval(quad,s3)
loc_scale=lambda s3: 2*quad[0]*s3+quad[1]
grid=np.arange(0,300,0.05)
s3_f=float(np.interp(s4_f,s4_of(grid),grid)); s3_e=float(np.interp(s4_e,s4_of(grid),grid))
print('photo-03 s interval matching the photo-04 trace: %.1f .. %.1f'%(s3_f,s3_e))
k_end=np.nonzero((s>240)&(cmin<19.5))[0].max(); s3_e_direct=float(s[k_end]); print('direct free end (chroma dip vanishes) s3=',s3_e_direct)
top=np.where(s>=44,topL,topC)
ok=(s>=s3_f-2)&(s<=s3_e-5)&np.isfinite(top)
w0=np.where(s>=44,1.0,0.5)
knots=[85.,140.,195.]            # same physical knot spacing as photo 04 (~70 px there = ~57 px here)
spl_top,sig_top=robust_lsq_spline(s[ok],top[ok],knots,w0=w0[ok])
res=top[ok]-spl_top(s[ok]); print('top-edge residual MAD-sigma %.2f px rms %.2f'%(sig_top,np.sqrt(np.mean(res**2))))
ss=np.arange(s3_f,s3_e+1e-6,0.5)
ci=np.c_[np.interp(ss,s,c[:,0]),np.interp(ss,s,c[:,1])]
ni=np.c_[np.interp(ss,s,n[:,0]),np.interp(ss,s,n[:,1])]; ni/=np.linalg.norm(ni,axis=1)[:,None]
o_top=spl_top(np.clip(ss,s3_f,s3_e-5))
T=T04/loc_scale(ss)
print('T03 at finger/free ends: %.2f %.2f'%(T[0],T[-1]))
upper=ci+o_top[:,None]*ni; center=ci+(o_top+T/2)[:,None]*ni; lower=ci+(o_top+T)[:,None]*ni
okb=np.isfinite(botC)&(s>s3_f)&(s<s3_e-3)
spl_b=robust_spline(s[okb],botC[okb],s_factor=0.8)
o_sil=spl_b(np.clip(ss,s3_f,s3_e-3))
sil_low=ci+o_sil[:,None]*ni
sil_w=o_sil-o_top
print('silhouette width (px) at s=60,120,180,240:',np.interp([60,120,180,240],ss,sil_w).round(1),' vs T',np.interp([60,120,180,240],ss,T).round(1))
np.savez(O+'p03_trace.npz',ss=ss,upper=upper,center=center,lower=lower,sil_low=sil_low,T=T,sil_w=sil_w,s3_f=s3_f,s3_e=s3_e,s3_e_direct=s3_e_direct,o_top=o_top,sig_top=sig_top,ni=ni)
from p03_p04_overlay import overlay
curves=[(upper,(0,0,255)),(lower,(255,80,0)),(center,(0,220,0)),(sil_low,(0,200,255))]
print(overlay('03',(230,500,350,620),8,curves,'p03_chk_a.png'))
print(overlay('03',(330,560,470,700),8,curves,'p03_chk_b.png'))
r=normalise(center[::-1])
print('chord %.1f  max camber %.4f at %.3f  min %.4f at %.3f  flip %g'%(r['chord_px'],r['max_camber'],r['x_max_camber'],r['min_camber'],r['x_min_camber'],r['flip']))
print('   y at x=0.1..0.9:',np.round(np.interp(np.arange(0.1,0.95,0.1),r['xx'],r['yy']),4))
