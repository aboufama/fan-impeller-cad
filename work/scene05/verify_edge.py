"""Independent sub-pixel edge estimate along normals of a closed contour.
Method (different from the author's gradient-max of smoothed L): local two-colour mixing model in LINEAR RGB.
alpha(t) = projection of colour profile onto (C_in - C_out); edge = alpha 0.5 crossing nearest to t=0.
Also a gradient-maximum estimate on the linear-luminance profile (sigma 1.0) for comparison."""
from verify_lib import *
from scipy.ndimage import map_coordinates, gaussian_filter1d
from skimage import measure

def srgb2lin(x):
    x = x.astype(np.float64)/255.0
    return np.where(x<=0.04045, x/12.92, ((x+0.055)/1.055)**2.4)

_LIN=None
def lin_img():
    global _LIN
    if _LIN is None:
        _LIN = srgb2lin(img())
    return _LIN

def resample_closed(P, step=1.0):
    P = np.asarray(P,float)
    Q = np.vstack([P, P[:1]])
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(Q,axis=0).T))]
    n = int(round(d[-1]/step))
    s = np.linspace(0, d[-1], n, endpoint=False)
    return np.c_[np.interp(s,d,Q[:,0]), np.interp(s,d,Q[:,1])]

def normals_closed(P, sm=3.0):
    # tangent from smoothed central differences (wrap); outward normal chosen via signed area
    x = gaussian_filter1d(P[:,0], sm, mode='wrap'); y = gaussian_filter1d(P[:,1], sm, mode='wrap')
    tx = np.roll(x,-1)-np.roll(x,1); ty = np.roll(y,-1)-np.roll(y,1)
    L = np.hypot(tx,ty)+1e-12; tx/=L; ty/=L
    area = 0.5*np.sum(P[:,0]*np.roll(P[:,1],-1)-np.roll(P[:,0],-1)*P[:,1])
    # for v-down coords: area>0 means clockwise on screen; outward normal = (ty,-tx) for clockwise
    if area>0: n = np.c_[ty,-tx]
    else: n = np.c_[-ty,tx]
    # curvature (deg per px) for filtering
    ang = np.unwrap(np.arctan2(ty,tx)); curv = np.abs(np.roll(ang,-1)-np.roll(ang,1))/2
    return n, curv

def edge_along_normals(P, N, tmax=7.0, dt=0.25, win=(3.0,6.0), search=4.0):
    I = lin_img()
    t = np.arange(-tmax, tmax+1e-9, dt)
    X = P[:,0,None] + t[None,:]*N[:,0,None]; Y = P[:,1,None] + t[None,:]*N[:,1,None]
    prof = np.stack([map_coordinates(I[:,:,c], [Y,X], order=3, mode='nearest') for c in range(3)], axis=-1)  # n x T x 3
    inn = (t<=-win[0])&(t>=-win[1]); out = (t>=win[0])&(t<=win[1])
    Cin = np.median(prof[:,inn,:],axis=1); Cout = np.median(prof[:,out,:],axis=1)
    d = Cin-Cout; contrast = np.linalg.norm(d,axis=1)
    alpha = np.einsum('ntc,nc->nt', prof-Cout[:,None,:], d)/(contrast[:,None]**2+1e-12)
    # half-level crossing nearest t=0 with alpha decreasing outward
    res = np.full(len(P), np.nan)
    a = alpha - 0.5
    for i in range(len(P)):
        s = np.where((a[i,:-1]>0)&(a[i,1:]<=0))[0]
        if len(s)==0: continue
        tc = t[s] + dt*a[i,s]/(a[i,s]-a[i,s+1])
        tc = tc[np.abs(tc)<=search]
        if len(tc)==0: continue
        res[i] = tc[np.argmin(np.abs(tc))]
    # gradient max on linear luminance
    lum = prof@np.array([0.0722,0.7152,0.2126])  # BGR order
    g = -gaussian_filter1d(lum, 1.0/dt, axis=1, order=1)
    msk = np.abs(t)<=search
    gm = np.where(msk[None,:], g, -np.inf)
    j = np.argmax(gm,axis=1)
    tg = np.full(len(P), np.nan)
    for i in range(len(P)):
        k=j[i]
        if 0<k<len(t)-1 and g[i,k]>0:
            y0,y1,y2 = g[i,k-1],g[i,k],g[i,k+1]
            den = y0-2*y1+y2
            off = 0.5*(y0-y2)/den if den!=0 else 0
            tg[i] = t[k]+off*dt
    return res, tg, contrast, alpha, t

def mask_boundary(mask):
    cs = measure.find_contours((mask>0).astype(float), 0.5)
    cs = sorted(cs, key=len, reverse=True)
    out=[]
    for c in cs:
        out.append(c[:,::-1].copy())  # (u,v)
    return out

if __name__=='__main__':
    import sys
    m = cv2.imread(D+(sys.argv[1] if len(sys.argv)>1 else 'mask_fan.png'),0)
    cs = mask_boundary(m)
    print('n contours', len(cs), [len(c) for c in cs[:5]])
    B = resample_closed(cs[0][:-1], 1.0)
    N, curv = normals_closed(B, 3.0)
    th, tg, con, alpha, t = edge_along_normals(B, N)
    ig = cv2.imread(D+'mask_ignore.png',0)
    inig = ig[np.clip(np.round(B[:,1]).astype(int),0,ig.shape[0]-1), np.clip(np.round(B[:,0]).astype(int),0,ig.shape[1]-1)]>0
    ok = np.isfinite(th)&(curv<0.08)&(~inig)&(con>0.05)
    print('points',len(B),'valid',ok.sum(), 'in ignore', inig.sum(), 'nan', np.isnan(th).sum())
    for name,v in (('half-level',th),('gradmax',tg)):
        vv=v[ok&np.isfinite(v)]
        print(name,'mean %.3f median %.3f std %.3f robust-std %.3f  |>1px| %d |>2px| %d'%(vv.mean(),np.median(vv),vv.std(),1.4826*np.median(np.abs(vv-np.median(vv))),(np.abs(vv)>1).sum(),(np.abs(vv)>2).sum()))
    np.savez(D+'verify_edge_mask.npz', B=B, N=N, curv=curv, th=th, tg=tg, con=con, inig=inig)
