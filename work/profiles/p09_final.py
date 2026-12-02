# photo 09: final trace, normalisation, overlay  (writes p09_trace.npz + p09_overlay.png; JSON by p06_p09_report.py)
# Primary trace ("B"): centre of the NEAR sawn face.
#   v <= V_SPLIT : +Z-side corner of the sawn face = crisp silhouette edge (sub-pixel spline, p09_s3.py)
#   v >  V_SPLIT : the broad (+Z) face becomes visible to the image right of the sawn face (sliver -> grey tongue);
#                  the corner of the sawn face is then the inked line (marker-ink remnant) left of that face,
#                  measured row by row as the local L minimum along a seeded path, smoothed by a spline.
#   centre = corner + t/2 toward the burr side; t = T0 in the body, tapering to T_END at the tip (thin blade edge).
# Alternative trace ("A"): crisp silhouette edge + T0/2 all the way (valid if the grey tongue is not the broad face).
import cv2, numpy as np, json, os
cv2.setNumThreads(1)
from p06_p09_lib import *
from p06_p09_norm import *
from scipy.interpolate import LSQUnivariateSpline
from scipy.ndimage import gaussian_filter1d
bgr,L,a,b,C=load('09.png')
f=np.load(O+'p09_cleanedge_fit.npz'); ce=f['ce']; sc=f['s']
T0=12.5; T0_SIG=2.5; T_END=4.0
S_FING=8.0; S_NEAR_END_A=251.0; S_TIP_A=303.0
V_SPLIT=664.0; TIP=np.array([519.5,765.5])
t_=tangents(ce); nin=np.c_[-t_[:,1],t_[:,0]]; assert nin[len(nin)//2,0]<0
ce_u_of_v=lambda v: np.interp(v,ce[:,1],ce[:,0])
# ---------- inked corner line in the end zone ----------
seed=np.array([(531,668),(529.5,680),(529,694),(528.5,703),(527,712),(525.5,720),(524,726),(522,731),(521,736),(521,742),(521.5,748),(520.5,757)],float)
Ls=cv2.GaussianBlur(L,(0,0),0.7)
ink=[]
for y in range(668,758):
    xp=np.interp(y,seed[:,1],seed[:,0]); xs=np.arange(int(round(xp))-3,int(round(xp))+4)
    prof=Ls[y,xs]; k=int(np.argmin(prof))
    if prof[k]>88 or k in (0,len(xs)-1): continue
    # parabolic sub-pixel minimum
    d=(prof[k-1]-prof[k+1])/(2*(prof[k-1]-2*prof[k]+prof[k+1])+1e-9)
    ink.append((xs[k]+np.clip(d,-0.5,0.5),y,prof[k]))
ink=np.array(ink)
print('ink-line points: %d of 90 rows; L at minimum median %.0f'%(len(ink),np.median(ink[:,2])))
INK_HALF=1.3   # the corner of the sawn face is taken at the left flank of the ink line
# spline u(v) through: silhouette edge for v in [600,V_SPLIT] (weight 3) + ink points - INK_HALF (weight 1) + tip
vv_ce=np.arange(600,V_SPLIT+0.1,2.0)
V=np.r_[vv_ce,ink[:,1],TIP[1]]; U=np.r_[ce_u_of_v(vv_ce),ink[:,0]-INK_HALF,TIP[0]+T_END/2]
W=np.r_[3*np.ones(len(vv_ce)),np.ones(len(ink)),3.0]
o=np.argsort(V); V=V[o];U=U[o];W=W[o]
kn=[630,664,690,712,730,748]
sp=LSQUnivariateSpline(V,U,kn,k=3,w=W)
for it in range(3):
    r=U-sp(V); w2=W*np.where(np.abs(r)<2.5,1,0.05); sp=LSQUnivariateSpline(V,U,kn,k=3,w=w2)
r=U-sp(V); mi=(W==1)
print('corner spline: rms resid ink pts %.2f px (inliers %.2f, n_out %d); silhouette pts %.2f px'%(np.sqrt(np.mean(r[mi]**2)),np.sqrt(np.mean(r[mi&(np.abs(r)<2.5)]**2)),(mi&(np.abs(r)>=2.5)).sum(),np.sqrt(np.mean(r[W==3][:-1]**2))))
# ---------- assemble corner curve (finger end -> tip) ----------
V_BLEND0=602.0; V_BLEND1=640.0   # the spline also fits the silhouette for v in [600,V_SPLIT]: blend there (no kink)
m_body=(sc>=S_FING)&(ce[:,1]<=V_BLEND1)
wbl=np.clip((ce[m_body,1]-V_BLEND0)/(V_BLEND1-V_BLEND0),0,1)[:,None]
body=ce[m_body]*(1-wbl)+np.c_[sp(ce[m_body,1]),ce[m_body,1]]*wbl
v_end=np.arange(ce[m_body,1].max()+0.5,TIP[1]+0.01,0.5)
corner=np.vstack([body,np.c_[sp(v_end),v_end]])
corner,sB=resample_polyline(corner,0.5)
tB=tangents(corner); nB=np.c_[-tB[:,1],tB[:,0]]
if nB[len(nB)//2,0]>0: nB=-nB
vB=corner[:,1]
thick=np.where(vB<=676,T0,np.where(vB<=727,T0+(T_END-T0)*(vB-676)/(727-676),T_END))
cenB=corner+nB*(thick/2)[:,None]; farB=corner+nB*thick[:,None]
zoneB=np.where(vB<=V_SPLIT,0,1)               # 0 body, 1 end zone (broad face visible beside the sawn face)
sigB=np.where(zoneB==0,np.hypot(0.25,T0_SIG/2*0.6),3.0)
# silhouette (outer +Z-side outline incl. visible broad face) for the whole length
m_all=(sc>=S_FING)&(sc<=S_TIP_A)
# ---------- alternative A ----------
offA=np.where(sc<=S_NEAR_END_A,T0/2,T0/2+(4.0-T0/2)*(sc-S_NEAR_END_A)/(S_TIP_A-S_NEAR_END_A))
cenA=ce+nin*offA[:,None]; mA_near=(sc>=S_FING)&(sc<=S_NEAR_END_A)
# ---------- burr envelope ----------
d=np.load(O+'p09_straight_ce.npz'); offs=d['offs']; Cf=gaussian_filter1d(d['C'],2,axis=0); burr=np.full(len(sc),np.nan)
for i in range(len(sc)):
    jj=np.where((offs>2)&(Cf[i]>14))[0]
    if len(jj): burr[i]=offs[jj[0]]
burr_px=ce+nin*np.nan_to_num(burr,nan=T0)[:,None]
# visible broad-face width (silhouette minus corner) along the end zone
bf=[]
for v in np.arange(668,760,4.0):
    bf.append((float(v),float(ce_u_of_v(v)-sp(v))))
bf=np.array(bf)
print('broad-face (silhouette - corner) width px at v:',np.round(bf[::3],1).tolist())
# ---------- normalisation ----------
clB=cenB[::-1]; QB,infB=normalise(clB); stB,_=shape_stats(QB)
QB0,infB0=normalise(cenB[zoneB==0][::-1]); stB0,_=shape_stats(QB0,nseg=4)
QA,infA=normalise(cenA[mA_near][::-1]); stA,_=shape_stats(QA)
QAf,infAf=normalise(cenA[m_all][::-1]); stAf,_=shape_stats(QAf)
print('B  chord %.1f arc %.1f'%(infB['chord_px'],arclen(clB)[-1]),json.dumps(stB)); print('   +y dir',infB['ey'],'flip',infB['flipped'])
print('B body only chord %.1f'%infB0['chord_px'],json.dumps(stB0))
print('A near chord %.1f'%infA['chord_px'],json.dumps(stA))
print('A full chord %.1f'%infAf['chord_px'],json.dumps(stAf))
for ns in (3,4,5,7):
    q,_=shape_stats(QB,nseg=ns); print(' B nseg',ns,'maxc %.4f @%.3f min %.4f @%.3f slopes %.1f %.1f nchg %d %s'%(q['max_camber'],q['max_camber_x'],q['min_y'],q['min_y_x'],q['slope_free_end_deg'],q['slope_finger_end_deg'],q['n_curvature_sign_changes'],np.round(q['inflection_x'],3)))
# thickness sensitivity of B: T0 -> T0 +- T0_SIG (parallel offset in the body, taper to the same tip)
for T in (T0-T0_SIG,T0+T0_SIG):
    th=np.where(vB<=676,T,np.where(vB<=727,T+(T_END-T)*(vB-676)/(727-676),T_END)); q,_=shape_stats(normalise((corner+nB*(th/2)[:,None])[::-1])[0])
    print(' B with T0=%.1f: maxc %.4f @%.3f min %.4f @%.3f'%(T,q['max_camber'],q['max_camber_x'],q['min_y'],q['min_y_x']))
np.savez(O+'p09_trace.npz',ce=ce,sc=sc,corner=corner,cenB=cenB,farB=farB,thick=thick,zoneB=zoneB,sigB=sigB,sB=sB,cenA=cenA,mA_near=mA_near,m_all=m_all,
         burr=burr,burr_px=burr_px,ink=ink,bf=bf,QB=QB,QA=QA,QAf=QAf,T0=T0,T0_SIG=T0_SIG,T_END=T_END,TIP=TIP,V_SPLIT=V_SPLIT,
         edge_sigma=float(1.4826*np.median(np.abs(f['resid']-np.median(f['resid'])))),ink_rms=float(np.sqrt(np.mean(r[mi&(np.abs(r)<2.5)]**2))))
# ---------------- overlay ----------------
x0,y0,x1,y1=440,455,570,785; z=6
def ov(draw=True):
    c=crop_up(bgr,x0,y0,x1,y1,z)
    if draw:
        draw_poly(c,ce[m_all],x0,y0,z,(0,200,0),1)                          # green: crisp silhouette edge (+Z side)
        draw_poly(c,corner[zoneB==1],x0,y0,z,(0,255,255),1)                  # yellow: inked corner of the sawn face (end zone)
        draw_poly(c,farB,x0,y0,z,(255,0,0),1)                                # blue: -Z-side boundary of the solid body (model)
        draw_poly(c,burr_px[m_all&np.isfinite(burr)],x0,y0,z,(255,0,255),1)  # magenta: burr envelope
        draw_poly(c,cenA[m_all&(sc>200)],x0,y0,z,(0,140,255),1)              # orange: alternative A
        draw_poly(c,cenB,x0,y0,z,(0,0,255),1)                                # red: centre line (primary)
        for p in ink[::3]:
            q=((p[:2]-[x0,y0]+0.5)*z-0.5).astype(int); cv2.circle(c,tuple(q),2,(255,255,0),-1,cv2.LINE_AA)
        for P,lab in ((cenB[0],'finger end of trace'),(cenB[np.argmin(np.abs(vB-V_SPLIT))],'end zone starts'),(cenB[-1],'free end')):
            q=((P-[x0,y0]+0.5)*z-0.5).astype(int); cv2.circle(c,tuple(q),6,(255,255,255),1,cv2.LINE_AA)
            cv2.putText(c,lab,(q[0]-170 if lab!='finger end of trace' else q[0]+10,q[1]+4),cv2.FONT_HERSHEY_SIMPLEX,0.5,(255,255,255),1,cv2.LINE_AA)
    return grid(c,x0,y0,x1,y1,z)
both=np.hstack([ov(False),ov(True)])
cv2.imwrite(O+'p09_overlay_tmp.png',both); os.replace(O+'p09_overlay_tmp.png',O+'p09_overlay.png')
# end-zone close-up 12x
x0,y0,x1,y1=495,650,548,775; z=12
c=crop_up(bgr,x0,y0,x1,y1,z)
draw_poly(c,ce[m_all],x0,y0,z,(0,200,0),1); draw_poly(c,corner[zoneB==1],x0,y0,z,(0,255,255),1); draw_poly(c,farB,x0,y0,z,(255,0,0),1)
draw_poly(c,cenA[m_all&(sc>200)],x0,y0,z,(0,140,255),1); draw_poly(c,cenB,x0,y0,z,(0,0,255),1)
for p in ink: 
    q=((p[:2]-[x0,y0]+0.5)*z-0.5).astype(int); cv2.circle(c,tuple(q),2,(255,255,0),-1,cv2.LINE_AA)
raw=grid(crop_up(bgr,x0,y0,x1,y1,z),x0,y0,x1,y1,z)
cv2.imwrite(O+'p09_overlay_end.png',np.hstack([raw,grid(c,x0,y0,x1,y1,z)]))
print('overlays written')
