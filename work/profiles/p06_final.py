# photo 06: final trace (defocused strip), normalisation, overlay
import cv2, numpy as np, json, os
cv2.setNumThreads(1)
from p06_p09_lib import *
from p06_p09_norm import *
from scipy.interpolate import LSQUnivariateSpline
bgr,L,a,b,C=load('06.png')
d=np.load(O+'p06_straight_seed.npz'); cl=d['cl']; s=d['s']; n=d['n']
f=np.load(O+'p06_s4_fit.npz'); sq=f['sq']; cq=f['cq']; sA=f['sA']; cA=f['cA']; wA=f['wA']; h0=float(f['W_TRUE'])/2
rows=np.load(O+'p06_s2_rows.npy')
def to_img(st,off):
    i=np.clip(np.round(np.asarray(st)/0.5).astype(int),0,len(cl)-1)
    return cl[i]+n[i]*np.asarray(off)[:,None]
S_FING=12.0; S_GAP0=214.0; S_GAP1=float(f['fC'][:,0].min()); S_FREE=float(f['S_END'])
cen=to_img(sq,cq)
# half width: measured FWHM/2 (smoothed) in the chroma zone; constant h0 elsewhere
okm=(rows[:,8]>0)&(rows[:,0]>=12)&(rows[:,0]<=214)
hw=np.interp(sq,rows[okm,0],np.convolve(np.pad(rows[okm,4],10,mode='edge'),np.ones(21)/21,'valid')/2)
hw=np.where(sq<=S_GAP0,hw,h0)
left=to_img(sq,cq+hw); right=to_img(sq,cq-hw)      # +offset = image left
zone=np.where(sq<=S_GAP0,0,np.where(sq<S_GAP1,1,2))  # 0 measured (chroma dip), 1 bridged over white bench strips, 2 free-end estimate
sig=np.where(zone==0,2.5,np.where(zone==1,6.0,5.0))
# raw measured centre points for display
rawA=to_img(sA,cA)
cl_ord=cen[::-1]                                   # free end -> fingers
Q,info=normalise(cl_ord); st,sp=shape_stats(Q,nseg=4)
print('visible chord px %.1f  arc px %.1f'%(info['chord_px'],arclen(cl_ord)[-1]))
print(json.dumps(st)); print('ey (convex side, image u,v):',info['ey'],'flipped',info['flipped'])
for ns in (3,4,5,6):
    q,_=shape_stats(Q,nseg=ns); print(' nseg',ns,'maxc %.4f @%.3f  miny %.4f @%.3f slopes %.1f %.1f  nchg %d %s'%(q['max_camber'],q['max_camber_x'],q['min_y'],q['min_y_x'],q['slope_free_end_deg'],q['slope_finger_end_deg'],q['n_curvature_sign_changes'],np.round(q['inflection_x'],3)))
# measured-zone-only shape (finger-side 46% of the arc): chord over that part only
m0=sq<=S_GAP0
Q0,info0=normalise(cen[m0][::-1]); st0,_=shape_stats(Q0,nseg=3)
print('measured zone only: chord px %.1f'%info0['chord_px'],json.dumps(st0))
np.savez(O+'p06_trace.npz',sq=sq,cq=cq,cen=cen,left=left,right=right,hw=hw,zone=zone,sig=sig,Q=Q)
# -------- overlay --------
x0,y0,x1,y1=320,395,560,900; z=4
def ov(draw=True):
    c=crop_up(bgr,x0,y0,x1,y1,z)
    if draw:
        for zz,col in ((0,(0,0,255)),(1,(0,160,255)),(2,(0,220,255))):
            mm=zone==zz
            draw_poly(c,cen[mm],x0,y0,z,col,1)
        draw_poly(c,left[zone==0],x0,y0,z,(0,200,0),1); draw_poly(c,right[zone==0],x0,y0,z,(255,0,0),1)
        draw_poly(c,left[zone>0],x0,y0,z,(0,120,0),1)
        for p in rawA[::6]:
            q=((p-[x0,y0]+0.5)*z-0.5).astype(int); cv2.circle(c,tuple(q),1,(255,255,0),-1,cv2.LINE_AA)
        for st_,lab in ((S_FING,'finger end of trace'),(S_GAP0,'below: bridged over white bench strips (low conf.)'),(S_GAP1,'free-end estimate'),(S_FREE,'free end')):
            i=np.argmin(np.abs(sq-st_)); q=((cen[i]-[x0,y0]+0.5)*z-0.5).astype(int)
            cv2.circle(c,tuple(q),5,(0,255,255),1,cv2.LINE_AA); cv2.putText(c,lab,(q[0]+10,q[1]+4),cv2.FONT_HERSHEY_SIMPLEX,0.45,(0,255,255),1,cv2.LINE_AA)
    return grid(c,x0,y0,x1,y1,z)
both=np.hstack([ov(False),ov(True)])
cv2.imwrite(O+'p06_overlay_tmp.png',both); os.replace(O+'p06_overlay_tmp.png',O+'p06_overlay.png'); print('overlay',both.shape)
