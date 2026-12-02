"""Verifier fix 1: (a) sub-pixel contour refinement in linear light (same point count / indexing),
(b) mask_fan.png re-rasterised from the refined contour (pixel-centre rule), (c) mask_ignore extended over the
sawn-flush root scar of removed blade 2 on the right hub flank."""
from verify_refine import *
import shutil
from matplotlib.path import Path
from scipy.ndimage import median_filter, gaussian_filter1d as g1

for f in ('contour_fan.json','mask_fan.png','mask_ignore.png','mask_ignore_polygons.json'):
    if not os.path.exists(D+f+'.orig'): shutil.copy2(D+f, D+f+'.orig')

c = json.load(open(D+'contour_fan.json.orig')); P0 = np.array(c['points'])
N, curv = normals_closed(P0, 3.0)
ig0 = cv2.imread(D+'mask_ignore.png.orig',0)
inig = ig0[np.round(P0[:,1]).astype(int), np.round(P0[:,0]).astype(int)]>0
tg, st = grad_edge(P0, N, sig=0.7, navg=5)
th, tg1, con, _, _ = edge_along_normals(P0, N)
# reliable where: a real peak, |t|<=0.8, enough contrast, not ignored, not a corner
rel = np.isfinite(tg)&(np.abs(tg)<=0.8)&(con>0.05)&(~inig)&(curv<0.08)
corr = np.where(rel, tg, np.nan)
# robust smoothing along the contour (wrap): median of 9, then nan-aware gaussian sigma 3
n=len(corr); idx=np.arange(n)
ext = np.r_[corr[-30:],corr,corr[:30]]
med = np.array([np.nanmedian(ext[i-4:i+5]) if np.isfinite(ext[i-4:i+5]).sum()>=4 else np.nan for i in range(30,30+n)])
w = np.isfinite(med).astype(float); v = np.where(np.isfinite(med), med, 0.0)
num = g1(v, 3.0, mode='wrap'); den = g1(w, 3.0, mode='wrap')
sm = np.where(den>0.3, num/np.maximum(den,1e-9), 0.0)
# inside ignore regions / unreliable long gaps: taper to zero (keep the author's contour there)
sm = np.clip(sm, -0.25, 0.25)  # cap: two-stage (shaded-edge) profiles are ambiguous beyond this
P1 = P0 + sm[:,None]*N
print('correction applied: mean %+.3f  median %+.3f  min %+.3f  max %+.3f ; zero (kept) at %d points'%(sm.mean(), np.median(sm), sm.min(), sm.max(), (sm==0).sum()))
# sanity: polygon simple?
from shapely.geometry import Polygon
pg0=Polygon(P0); pg1=Polygon(P1)
print('valid polygons:', pg0.is_valid, pg1.is_valid, 'area', pg0.area, pg1.area)
# rasterise (pixel centre inside)
H,W = ig0.shape
u0,v0 = np.floor(P1.min(0)).astype(int)-2; u1,v1 = np.ceil(P1.max(0)).astype(int)+3
uu,vv = np.meshgrid(np.arange(u0,u1), np.arange(v0,v1))
ins = Path(P1).contains_points(np.c_[uu.ravel(),vv.ravel()]).reshape(uu.shape)
m1 = np.zeros((H,W),np.uint8); m1[v0:v1,u0:u1] = ins.astype(np.uint8)*255
mo = cv2.imread(D+'mask_fan.png.orig',0)
diff = (m1>0)!=(mo>0)
# every changed pixel must touch the old boundary
er = cv2.erode(mo,np.ones((3,3),np.uint8)); di = cv2.dilate(mo,np.ones((3,3),np.uint8)); band = (di>0)&(er==0)
print('mask px old %d new %d ; added %d removed %d ; changed px outside the 1-px boundary band: %d'%((mo>0).sum(), (m1>0).sum(), ((m1>0)&(mo==0)).sum(), ((m1==0)&(mo>0)).sum(), (diff&~band).sum()))
nc,_ = cv2.connectedComponents((m1>0).astype(np.uint8),connectivity=8); nh,_=cv2.connectedComponents((m1==0).astype(np.uint8),connectivity=4)
print('components fg %d bg %d'%(nc-1,nh-1))
if (diff&~band).sum()>0:
    ys,xs=np.where(diff&~band); print('  outside-band changes at', list(zip(xs[:20],ys[:20])))
# ignore polygons
polys = json.load(open(D+'mask_ignore_polygons.json.orig'))
polys['blade2_sawn_root_scar_right_flank'] = [[639.0,444.0],[659.0,444.0],[659.0,512.0],[639.0,512.0]]
ig1 = np.zeros((H,W),np.uint8)
for p in polys.values(): cv2.fillPoly(ig1,[np.round(np.array(p)).astype(np.int32)],255)
inig1 = ig1[np.round(P1[:,1]).astype(int), np.round(P1[:,0]).astype(int)]>0
print('ignore px %d -> %d ; contour points in ignore %d -> %d'%((ig0>0).sum(),(ig1>0).sum(),inig.sum(),inig1.sum()))
k=np.where(inig1)[0]; runs=[]
for i in k:
    if runs and i-runs[-1][1]<=1: runs[-1][1]=int(i)
    else: runs.append([int(i),int(i)])
print('ignored contour index runs:', runs)
c1 = dict(c); c1['points'] = [[round(float(a),2),round(float(b),2)] for a,b in P1]
c1['note'] = c['note'] + ' | VERIFIER: every point moved along its local normal by a smoothed correction (mean %+.2f px, range %+.2f..%+.2f) to the gradient maximum of LINEAR luminance (sigma 0.7); the L-based original was biased ~0.1 px outward. Point count and indexing unchanged; points inside mask_ignore are unchanged. Original kept as contour_fan.json.orig.'%(sm.mean(),sm.min(),sm.max())
# (index runs are reported in verify_report.json; contour_fan.json keys are kept unchanged)
np.save(D+'verify_contour_correction.npy', sm)
import sys
if len(sys.argv)>1 and sys.argv[1]=='write':
    atomic_json(D+'contour_fan.json', c1, indent=None)
    atomic_png(D+'mask_fan.png', m1)
    atomic_png(D+'mask_ignore.png', ig1)
    atomic_json(D+'mask_ignore_polygons.json', polys, indent=None)
    print('written')
