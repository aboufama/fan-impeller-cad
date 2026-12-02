# Guided sub-pixel tracing: a rough guide polyline is snapped to the gradient maximum (edge)
# or to the ridge/valley extremum (thin line) along its normals, with a dynamic-programming
# continuity constraint.
import sys; sys.path.insert(0,'/home/user/fan-cad/work/edges01')
from common import *
from scipy import ndimage as ndi
from scipy.interpolate import splprep, splev

_cache = {}
def derivs(L, s):
    if s not in _cache:
        _cache[s] = dict(g = ndi.gaussian_filter(L, s),
            gx = ndi.gaussian_filter(L, s, order=(0,1)), gy = ndi.gaussian_filter(L, s, order=(1,0)),
            gxx= ndi.gaussian_filter(L, s, order=(0,2)), gyy= ndi.gaussian_filter(L, s, order=(2,0)),
            gxy= ndi.gaussian_filter(L, s, order=(1,1)))
    return _cache[s]
def samp(I, P, order=1):
    return ndi.map_coordinates(I, [P[...,1], P[...,0]], order=order, mode='nearest')

def resample(guide, step=1.0, smooth=True):
    g = np.asarray(guide, float)
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(g,axis=0),axis=1))]
    keep = np.r_[True, np.diff(d)>1e-6]; g=g[keep]; d=d[keep]
    n = max(2, int(round(d[-1]/step))+1)
    t = np.linspace(0, d[-1], n)
    if smooth and len(g)>=4:
        tck,_ = splprep([g[:,0],g[:,1]], u=d, s=0, k=3)
        x,y = splev(t, tck); return np.stack([x,y],1)
    if smooth and len(g)==3:
        tck,_ = splprep([g[:,0],g[:,1]], u=d, s=0, k=2)
        x,y = splev(t, tck); return np.stack([x,y],1)
    return np.stack([np.interp(t,d,g[:,0]), np.interp(t,d,g[:,1])],1)

def normals(p):
    t = np.gradient(p, axis=0); t /= (np.linalg.norm(t,axis=1,keepdims=True)+1e-12)
    return np.stack([-t[:,1], t[:,0]],1)     # left-hand normal on screen = tangent rotated +90deg (u->v)

def trace(L, guide, mode='edge', hw=4.0, sigma=1.0, sign=0, lam=1.0, step=0.25, pre_resampled=False, prior=0.0):
    """mode: 'edge' (sign=+1: L increases along +n, -1: decreases, 0: either), 'dark', 'bright'.
       n = normal = tangent rotated by +90 deg (from +u toward +v).
       returns dict(pts, d, score, n, guide)"""
    G = derivs(L, sigma)
    g = np.asarray(guide,float) if pre_resampled else resample(guide)
    n = normals(g)
    D = np.arange(-hw, hw+1e-6, step)
    P = g[:,None,:] + D[None,:,None]*n[:,None,:]
    if mode=='edge':
        S = samp(G['gx'],P)*n[:,None,0] + samp(G['gy'],P)*n[:,None,1]
        S = sign*S if sign else np.abs(S)
    else:
        S = samp(G['gxx'],P)*n[:,None,0]**2 + 2*samp(G['gxy'],P)*n[:,None,0]*n[:,None,1] + samp(G['gyy'],P)*n[:,None,1]**2
        if mode=='bright': S = -S
    S = np.maximum(S, 0)
    sc = np.percentile(S.max(1), 60)+1e-9
    Sn = S/sc - prior*(D[None,:]/hw)**2
    # Viterbi
    N,M = Sn.shape
    pen = lam*(D[:,None]-D[None,:])**2
    acc = Sn[0].copy(); back = np.zeros((N,M),int)
    for i in range(1,N):
        tot = acc[None,:]-pen           # tot[j,k]: come from k to j
        back[i] = np.argmax(tot,axis=1); acc = tot[np.arange(M),back[i]] + Sn[i]
    j = np.zeros(N,int); j[-1]=np.argmax(acc)
    for i in range(N-1,0,-1): j[i-1]=back[i,j[i]]
    # sub-step refinement
    jj = np.clip(j,1,M-2); s0=S[np.arange(N),jj]; sp=S[np.arange(N),jj+1]; sm=S[np.arange(N),jj-1]
    den = sp+sm-2*s0; off = np.where(den<-1e-12, 0.5*(sm-sp)/den, 0.0); off=np.clip(off,-1,1)
    d = D[jj]+off*step
    pts = g + d[:,None]*n
    return dict(pts=pts, d=d, score=s0, n=n, guide=g, at_limit=(j<=0)|(j>=M-1))

def contrast_edge(L, pts, n, off=2.0, s=0.7):
    g = derivs(L, s)['g']
    return samp(g, pts+off*n) - samp(g, pts-off*n)      # >0: brighter on the +n side
def contrast_line(L, pts, n, off=2.5, s=0.7):
    g = derivs(L, s)['g']
    return samp(g, pts) - 0.5*(samp(g, pts+off*n)+samp(g, pts-off*n))   # <0: dark line
def roughness(d):
    if len(d)<7: return float(np.std(d-np.mean(d)))
    sm = ndi.gaussian_filter1d(d, 3, mode='nearest')
    r = d-sm; return float(1.4826*np.median(np.abs(r-np.median(r))))
