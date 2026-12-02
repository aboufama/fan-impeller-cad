# photo 06, step 4 (replaces step 3): centre line of the sawn face
#  zone A  (s 12..214, band against skin/bench): midpoint of the chroma dip (from p06_s2_rows.npy)
#  zone B  (band crossing the white bench strips): ridge of the blurred dark-grey (inked) sawn face in L after removing
#          the sharp in-focus dark gap lines by a grey closing
#  zone C  (free end, against bench on the left / the strip's own white broad face on the right):
#          left chroma half-level edge + half the assumed true sawn-face width
import cv2, numpy as np
cv2.setNumThreads(1)
from scipy.ndimage import gaussian_filter1d
from scipy.interpolate import LSQUnivariateSpline
from p06_p09_lib import *
from p09_show import show
bgr,L,a,b,C=load('06.png')
d=np.load(O+'p06_straight_seed.npz'); offs=d['offs']; s=d['s']; cl=d['cl']; n=d['n']; S=d['S']
rows=np.load(O+'p06_s2_rows.npy')
ok=(rows[:,8]>0)&(rows[:,0]>=12)&(rows[:,0]<=214)
sA=rows[ok,0]; cA=rows[ok,3]; wA=rows[ok,4]
W_TRUE=12.0   # assumed true sawn-face width at the free end [px] (not measurable here; 8..16 plausible)
def to_frame(P):
    """image points -> (station, offset) in the seed frame (nearest point on the seed polyline)"""
    out=[]
    for p in P:
        dd=np.hypot(cl[:,0]-p[0],cl[:,1]-p[1]); i=np.argmin(dd)
        out.append((s[i],(p-cl[i])@n[i]))
    return np.array(out)
# ---- zone B: grey ridge
L8=np.clip(L*2.55,0,255).astype(np.uint8)
ker=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(9,9))
Lc=cv2.morphologyEx(L8,cv2.MORPH_CLOSE,ker).astype(np.float32)/2.55      # sharp dark lines (<8 px) removed
Lc=cv2.GaussianBlur(Lc,(0,0),2.0)
cv2.imwrite(O+'p06_closed_L.png',cv2.resize(np.clip((Lc[600:900,400:560]-55)/45*255,0,255).astype(np.uint8),None,fx=4,fy=4,interpolation=cv2.INTER_CUBIC))
# predicted path from the first-pass fit
f=np.load(O+'p06_s3_fit.npz'); i0=np.clip(np.round(f['sq']/0.5).astype(int),0,len(cl)-1); pred=cl[i0]+n[i0]*f['cq'][:,None]
pred=np.vstack([pred,cl[int(450/0.5):int(500/0.5):2]])
B=[]
for y in range(640,808,2):
    xp=np.interp(y,pred[:,1],pred[:,0])
    xs=np.arange(int(xp)-16,int(xp)+17)
    prof=Lc[y,xs]
    white=np.percentile(prof,90)
    deficit=np.clip(white-prof,0,None); dd=np.clip(deficit-0.5*deficit.max(),0,None)
    if deficit.max()<5: continue
    B.append((float((dd*xs).sum()/dd.sum()),y,float(deficit.max())))
B=np.array(B)
# ---- zone C: left chroma edge + W_TRUE/2
Cs=cv2.GaussianBlur(C,(0,0),1.5); Ce=[]
for y in range(822,875,2):   # rows 812-820 are contaminated by the white bottom end of bench strip 5
    xs=np.arange(460,512); prof=Cs[y,xs]
    bg=np.median(prof[:10]); core=prof[(xs>=490)&(xs<=505)].min(); thr=0.5*(bg+core)
    k=np.where(prof<thr)[0][0]
    xe=xs[k-1]+(thr-prof[k-1])/(prof[k]-prof[k-1])
    Ce.append((xe+W_TRUE/2,y,xe))
Ce=np.array(Ce)
# the left edge of the last ~8 px (v > 866) is disturbed by the shadow of the loose blade under the tip:
# replace those rows by the straight continuation of the rows v = 836..866
mfit=(Ce[:,1]>=836)&(Ce[:,1]<=866); pl=np.polyfit(Ce[mfit,1],Ce[mfit,0],1)
mext=Ce[:,1]>866; Ce[mext,0]=np.polyval(pl,Ce[mext,1]); Ce[mext,2]=Ce[mext,0]-W_TRUE/2
print('free-end rows v>866 extrapolated along slope du/dv = %.3f'%pl[0])
print('zone B ridge (x,y,deficit):'); print(np.round(B[::8],1))
print('zone C (centre x, y, left edge x):'); print(np.round(Ce[::4],1))
fB=to_frame(B[:,:2]); fC=to_frame(Ce[:,:2])
sAll=np.r_[sA,fB[:,0],fC[:,0]]; cAll=np.r_[cA,fB[:,1],fC[:,1]]
wAll=np.r_[np.ones(len(sA)),0.25*np.ones(len(fB)),0.35*np.ones(len(fC))]
o=np.argsort(sAll); sAll=sAll[o]; cAll=cAll[o]; wAll=wAll[o]
S_END=float(fC[:,0].max())
knots=[60,110,160,215,270,330,390]   # no knot inside the free-end zone (avoids a spline end wiggle)
sp=LSQUnivariateSpline(sAll,cAll,knots,k=3,w=wAll)
for it in range(3):
    r=cAll-sp(sAll)
    w2=wAll*np.where(np.abs(r)<np.where(wAll==1,2.0,8.0),1,0.05)
    sp=LSQUnivariateSpline(sAll,cAll,knots,k=3,w=w2)
r=cAll-sp(sAll)
for nm,mk in (('A chroma dip',wAll==1),('B grey ridge',wAll==0.25),('C free end',wAll==0.35)):
    print('resid rms zone %s: %.2f px (n=%d)'%(nm,np.sqrt(np.mean(r[mk]**2)),mk.sum()))
print('free end station %.1f'%S_END, ' image',Ce[-1])
sq=np.arange(12,S_END+0.01,1.0)
np.savez(O+'p06_s4_fit.npz',sq=sq,cq=sp(sq),sA=sA,cA=cA,wA=wA,fB=fB,fC=fC,B=B,Ce=Ce,W_TRUE=W_TRUE,S_END=S_END,
         rmsA=np.sqrt(np.mean(r[wAll==1]**2)),rmsB=np.sqrt(np.mean(r[wAll==0.25]**2)),rmsC=np.sqrt(np.mean(r[wAll==0.35]**2)))
m=(offs>=-45)&(offs<=45)
show(S[:,m],s[-1],'p06_st2',-45,45,zx=4,k=2,curves=[(sq,sp(sq),(0,0,255)),(sA,cA,(0,255,0)),(fB[:,0],fB[:,1],(255,0,255)),(fC[:,0],fC[:,1],(255,128,0))])
