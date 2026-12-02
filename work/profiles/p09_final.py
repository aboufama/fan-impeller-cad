# photo 09: final trace, normalisation, overlay, JSON
import cv2, numpy as np, json, os
cv2.setNumThreads(1)
from p06_p09_lib import *
from p06_p09_norm import *
bgr,L,a,b,C=load('09.png')
f=np.load(O+'p09_cleanedge_fit.npz'); ce=f['ce']; sc=f['s']; edge_sigma=float(1.4826*np.median(np.abs(f['resid']-np.median(f['resid']))))
t=tangents(ce); nin=np.c_[-t[:,1],t[:,0]]            # (+offset) -> into the strip (image left, -u)
assert nin[len(nin)//2,0]<0
T0=12.5; T0_SIG=2.5                                     # sawn-face thickness [px] and its uncertainty (see notes)
S_FING=8.0; S_NEAR_END=251.0; S_TIP=303.0               # stations along the clean edge [px]
off=np.where(sc<=S_NEAR_END,T0/2,T0/2+(4.0-T0/2)*(sc-S_NEAR_END)/(S_TIP-S_NEAR_END))
cen=ce+nin*off[:,None]
far=ce+nin*np.where(sc<=S_NEAR_END,T0,T0+(8.0-T0)*(sc-S_NEAR_END)/(S_TIP-S_NEAR_END))[:,None]
m_all=(sc>=S_FING)&(sc<=S_TIP); m_near=(sc>=S_FING)&(sc<=S_NEAR_END)
# burr envelope (end of achromatic material on the -Z side) from the straightened chroma map
d=np.load(O+'p09_straight_ce.npz'); offs=d['offs']; Cs=d['C']
from scipy.ndimage import gaussian_filter1d
Cf=gaussian_filter1d(Cs,2,axis=0); burr=np.full(len(sc),np.nan)
for i in range(len(sc)):
    jj=np.where((offs>2)&(Cf[i]>14))[0]
    if len(jj): burr[i]=offs[jj[0]]
burr_px=ce+nin*np.nan_to_num(burr,nan=T0)[:,None]
def order_free_to_finger(A,m): return A[m][::-1]
step=10  # 0.5 px sampling -> every 5 px
cl_near=order_free_to_finger(cen,m_near); cl_all=order_free_to_finger(cen,m_all)
Qn,infn=normalise(cl_near); Qa,infa=normalise(cl_all)
stn,spn=shape_stats(Qn); sta,spa=shape_stats(Qa)
# same for the clean edge itself (thickness-free, most precise curve)
Qe,infe=normalise(order_free_to_finger(ce,m_near)); ste,_=shape_stats(Qe)
print('near-face chord px %.1f  full silhouette chord px %.1f'%(infn['chord_px'],infa['chord_px']))
print('near:',json.dumps(stn)); print('all :',json.dumps(sta)); print('clean edge only:',json.dumps(ste))
# sensitivity: number of spline segments
for ns in (3,4,5,7,9):
    q,_=shape_stats(Qn,nseg=ns); print(' nseg',ns,'maxc %.4f @%.3f  slopes %.1f %.1f  nchg %d %s resid %.4f'%(q['max_camber'],q['max_camber_x'],q['slope_free_end_deg'],q['slope_finger_end_deg'],q['n_curvature_sign_changes'],np.round(q['inflection_x'],3),q['rms_fit_resid']))
# convex side in the image
print('convex side normal (image u,v):',infn['ey'],' flipped:',infn['flipped'])
np.savez(O+'p09_trace.npz',ce=ce,sc=sc,cen=cen,far=far,burr=burr,burr_px=burr_px,m_all=m_all,m_near=m_near,Qn=Qn,Qa=Qa,off=off)
# ---------------- overlay ----------------
x0,y0,x1,y1=440,455,570,785; z=6
def ov(draw_curves=True):
    c=crop_up(bgr,x0,y0,x1,y1,z)
    if draw_curves:
        draw_poly(c,ce[m_all],x0,y0,z,(0,200,0),1)                 # +Z-side boundary (clean edge): green
        draw_poly(c,far[m_near],x0,y0,z,(255,0,0),1)               # -Z-side boundary of solid body (constant-thickness model): blue
        draw_poly(c,far[m_all&~m_near],x0,y0,z,(255,128,0),1)
        draw_poly(c,burr_px[m_all&np.isfinite(burr)],x0,y0,z,(255,0,255),1)   # burr envelope: magenta
        draw_poly(c,cen[m_near],x0,y0,z,(0,0,255),1)               # centre line near face: red
        draw_poly(c,cen[m_all&~m_near],x0,y0,z,(0,160,255),1)      # end-zone extension: orange
        for st,lab in ((S_FING,'finger end of trace'),(S_NEAR_END,'end of sawn face'),(S_TIP,'tip of silhouette')):
            i=int(round(st/0.5)); p=((cen[i]-[x0,y0]+0.5)*z-0.5).astype(int)
            cv2.circle(c,tuple(p),5,(0,255,255),1,cv2.LINE_AA); cv2.putText(c,lab,(p[0]+10,p[1]+4),cv2.FONT_HERSHEY_SIMPLEX,0.5,(0,255,255),1,cv2.LINE_AA)
    return grid(c,x0,y0,x1,y1,z)
both=np.hstack([ov(False),ov(True)])
cv2.imwrite(O+'p09_overlay_tmp.png',both); os.replace(O+'p09_overlay_tmp.png',O+'p09_overlay.png')
print('overlay',both.shape)
