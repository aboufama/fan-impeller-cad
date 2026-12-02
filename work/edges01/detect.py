# Automatic candidate extraction: sub-pixel Canny chains (L and local-contrast-normalised L)
# and Steger-type ridge/valley lines, inside the fan mask eroded by 2 px.
import sys; sys.path.insert(0,'/home/user/fan-cad/work/edges01')
from common import *
from scipy import ndimage as ndi
from skimage.feature import canny
from skimage.morphology import skeletonize
import pickle

img = load_img(); L = load_L(img); m = load_mask()>0
er = cv2.erode(m.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(5,5)))>0   # ~2 px
H,W = L.shape

def gauss_derivs(I, s):
    g  = ndi.gaussian_filter(I, s)
    gx = ndi.gaussian_filter(I, s, order=(0,1)); gy = ndi.gaussian_filter(I, s, order=(1,0))
    gxx= ndi.gaussian_filter(I, s, order=(0,2)); gyy= ndi.gaussian_filter(I, s, order=(2,0))
    gxy= ndi.gaussian_filter(I, s, order=(1,1))
    return g,gx,gy,gxx,gyy,gxy

def trace_chains(bw):
    """ordered pixel chains from a thin binary map; junction pixels split chains"""
    bw = skeletonize(bw)
    K = np.ones((3,3)); nb = ndi.convolve(bw.astype(int), K, mode='constant') - bw
    junc = bw & (nb>=3)
    b2 = bw & ~junc
    lab,n = ndi.label(b2, structure=np.ones((3,3)))
    chains=[]
    objs = ndi.find_objects(lab)
    for i,sl in enumerate(objs):
        ys,xs = np.nonzero(lab[sl]==i+1)
        ys = ys+sl[0].start; xs = xs+sl[1].start
        pts = set(zip(xs.tolist(),ys.tolist()))
        if len(pts)<2: continue
        def nbrs(p):
            return [(p[0]+dx,p[1]+dy) for dx in (-1,0,1) for dy in (-1,0,1) if (dx or dy) and (p[0]+dx,p[1]+dy) in pts]
        ends=[p for p in pts if len(nbrs(p))==1]
        start = ends[0] if ends else next(iter(pts))
        chain=[start]; seen={start}
        cur=start
        while True:
            nn=[q for q in nbrs(cur) if q not in seen]
            if not nn: break
            # prefer 4-neighbours
            nn.sort(key=lambda q: abs(q[0]-cur[0])+abs(q[1]-cur[1]))
            cur=nn[0]; chain.append(cur); seen.add(cur)
        chains.append(np.array(chain,float))
    return chains

def bil(I, pts):
    return ndi.map_coordinates(I, [pts[:,1],pts[:,0]], order=1, mode='nearest')

def subpix_edge(chain, gx, gy):
    mag = np.hypot(gx,gy)
    gxx_ = bil(gx,chain); gyy_ = bil(gy,chain)
    n = np.stack([gxx_,gyy_],1); nn = np.linalg.norm(n,axis=1,keepdims=True)+1e-9; n/=nn
    m0 = bil(mag,chain); mp = bil(mag,chain+n); mm = bil(mag,chain-n)
    den = (mp+mm-2*m0); off = np.where(np.abs(den)>1e-9, 0.5*(mm-mp)/den, 0); off=np.clip(off,-0.7,0.7)
    return chain+off[:,None]*n, m0, n

cands=[]
def add(kind, scale, pts, strength, normal=None, sign=None):
    if len(pts)<6: return
    cands.append(dict(kind=kind, scale=scale, pts=pts, strength=float(np.median(strength)), n=normal, sign=sign))

# ---- 1. Canny on L, two scales
for s,lo,hi in ((1.0,0.5,1.2),(2.0,0.25,0.6)):
    g,gx,gy,gxx,gyy,gxy = gauss_derivs(L,s)
    e = canny(L, sigma=s, low_threshold=lo, high_threshold=hi, mask=er)
    for ch in trace_chains(e):
        p,st,n = subpix_edge(ch,gx,gy)
        add('edgeL',s,p,st,n)
# ---- 2. Canny on locally contrast-normalised L
mu = ndi.gaussian_filter(L, 8); sd = np.sqrt(np.maximum(ndi.gaussian_filter((L-mu)**2, 8),0))
# restrict normalisation statistics to the fan interior to avoid the bench dominating near the outline
Lm = np.where(m, L, np.nan)
wsum = ndi.gaussian_filter(m.astype(np.float32), 8)+1e-6
mu2 = ndi.gaussian_filter(np.where(m,L,0), 8)/wsum
sd2 = np.sqrt(np.maximum(ndi.gaussian_filter(np.where(m,(L-mu2)**2,0), 8)/wsum,0))
LCN = np.where(m, (L-mu2)/(sd2+1.0), 0).astype(np.float32)
np.save(OUT+'/lcn.npy', LCN)
for s,lo,hi in ((1.2,0.12,0.3),):
    g,gx,gy,gxx,gyy,gxy = gauss_derivs(LCN,s)
    e = canny(LCN, sigma=s, low_threshold=lo, high_threshold=hi, mask=er)
    for ch in trace_chains(e):
        p,st,n = subpix_edge(ch,gx,gy)
        add('edgeN',s,p,st,n)
# ---- 3. Steger lines (dark = valley, bright = ridge) on L
for s,thr in ((1.2,0.35),(2.2,0.12)):
    g,gx,gy,gxx,gyy,gxy = gauss_derivs(L,s)
    tr = gxx+gyy; dt = np.sqrt(((gxx-gyy)/2)**2+gxy**2)
    l1 = tr/2+dt; l2 = tr/2-dt          # l1>=l2
    for sign,lam in ((+1,l1),(-1,l2)):   # +1: dark line (max positive curvature), -1: bright line
        # eigenvector for lam
        nx = gxy; ny = lam-gxx
        nrm = np.hypot(nx,ny); bad = nrm<1e-9
        nx = np.where(bad,1,nx/(nrm+1e-12)); ny = np.where(bad,0,ny/(nrm+1e-12))
        t = -(gx*nx+gy*ny)/(lam+1e-12*np.sign(lam+1e-30))
        ok = (np.abs(t*nx)<=0.6)&(np.abs(t*ny)<=0.6)&(sign*lam>thr)&(np.abs(lam)>np.abs(tr-lam)*1.0)&er
        for ch in trace_chains(ok):
            ix = ch[:,0].astype(int); iy = ch[:,1].astype(int)
            p = ch + np.stack([t[iy,ix]*nx[iy,ix], t[iy,ix]*ny[iy,ix]],1)
            add('dark' if sign>0 else 'bright', s, p, np.abs(lam[iy,ix]), np.stack([nx[iy,ix],ny[iy,ix]],1))
for i,c in enumerate(cands): c['id']=i
print(len(cands), 'candidates')
from collections import Counter
print(Counter((c['kind'],c['scale']) for c in cands))
pickle.dump(cands, open(OUT+'/cands.pkl','wb'))
