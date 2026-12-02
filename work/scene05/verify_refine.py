"""Sub-pixel refinement of the fan contour in LINEAR light (removes the outward bias of the L-gradient-max contour).
Keeps the number and order of contour points: every point only moves along its local normal."""
from verify_edge import *
from scipy.ndimage import median_filter, uniform_filter1d

def grad_edge(P, N, sig=0.7, search=1.5, dt=0.125, tmax=5.0, navg=5):
    I = lin_img(); lum = I@np.array([0.0722,0.7152,0.2126])
    t = np.arange(-tmax, tmax+1e-9, dt)
    X = P[:,0,None]+t[None]*N[:,0,None]; Y = P[:,1,None]+t[None]*N[:,1,None]
    pr = map_coordinates(lum, [Y,X], order=3, mode='nearest')
    if navg>1: pr = uniform_filter1d(pr, navg, axis=0, mode='wrap')
    g = -gaussian_filter1d(pr, sig/dt, axis=1, order=1)
    msk = np.abs(t)<=search
    gm = np.where(msk[None], g, -np.inf); j = np.argmax(gm,axis=1)
    out = np.full(len(P), np.nan); strength=np.zeros(len(P))
    for i,k in enumerate(j):
        if not (msk[k-1] and msk[k+1]): continue   # maximum at the border of the search window: not a peak
        y0,y1,y2 = g[i,k-1],g[i,k],g[i,k+1]
        if y1<=0 or y1<y0 or y1<y2: continue
        den = y0-2*y1+y2
        out[i] = t[k] + (0.5*(y0-y2)/den*dt if den!=0 else 0); strength[i]=y1
    return out, strength

if __name__=='__main__':
    c = json.load(open(D+'contour_fan.json.orig' if os.path.exists(D+'contour_fan.json.orig') else D+'contour_fan.json'))
    P = np.array(c['points'])
    N, curv = normals_closed(P, 3.0)
    ig = cv2.imread(D+'mask_ignore.png.orig' if os.path.exists(D+'mask_ignore.png.orig') else D+'mask_ignore.png',0)
    inig = ig[np.round(P[:,1]).astype(int), np.round(P[:,0]).astype(int)]>0
    for sig in (0.5,0.7,1.0):
        for navg in (1,5):
            tg,st = grad_edge(P,N,sig=sig,navg=navg)
            ok = np.isfinite(tg)&(~inig)&(curv<0.08)
            v = tg[ok]
            print('sigma %.1f navg %d: n=%d mean %+.3f median %+.3f std %.3f rstd %.3f  nan(not ignored) %d'%(sig,navg,ok.sum(),v.mean(),np.median(v),v.std(),1.4826*np.median(np.abs(v-np.median(v))),(np.isnan(tg)&~inig).sum()))
