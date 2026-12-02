import sys; sys.path.insert(0,'/home/user/fan-cad/work/edges01')
from common import *
from scipy.optimize import least_squares
def ell_pts(p, t):
    cx,cy,a,b,th = p; c,s = np.cos(th),np.sin(th)
    x = a*np.cos(t); y = b*np.sin(t); return np.stack([cx+c*x-s*y, cy+s*x+c*y],1)
def ell_dist(p, pts):
    # approximate signed orthogonal distance via dense sampling
    t = np.linspace(0,2*np.pi,4000,endpoint=False); q = ell_pts(p,t)
    from scipy.spatial import cKDTree
    d,i = cKDTree(q).query(pts)
    cx,cy = p[0],p[1]
    sgn = np.sign(np.hypot(pts[:,0]-cx,pts[:,1]-cy)-np.hypot(q[i,0]-cx,q[i,1]-cy))
    return d*sgn
def fit(pts, p0):
    r = least_squares(lambda p: ell_dist(p,pts), p0, loss='soft_l1', f_scale=1.0)
    return r.x
if __name__=='__main__':
    C = np.array(json.load(open(SC+'/contour_fan.json')),float)
    hub = json.load(open(SC+'/hub.json')); E = [f for f in hub['features'] if f['name']=='wall_silhouette_far'][0]
    p0 = [E['cx'],E['cy'],E['a'],E['b'],np.deg2rad(E['theta_deg'])]
    g45 = C[959+3:1024-2]; g50 = C[1510+3:1567-2]; g01 = C[2042+3:2062-2]
    print('gap45 v-range', g45[:,1].min(), g45[:,1].max(), 'u', g45[:,0].min(), g45[:,0].max())
    for vmax in (700, 625, 610):
        sel = g45[g45[:,1]<vmax]
        pts = np.vstack([sel,g50,g01])
        p = fit(pts,p0)
        print('vmax',vmax,'n',len(sel),len(g50),len(g01),'ellipse cx %.2f cy %.2f a %.2f b %.2f th %.2f deg'%(p[0],p[1],p[2],p[3],np.rad2deg(p[4])),
              'rms %.2f'%np.sqrt(np.mean(ell_dist(p,pts)**2)), 'res g45 %.2f g50 %.2f g01 %.2f'%(np.abs(ell_dist(p,sel)).mean(),np.abs(ell_dist(p,g50)).mean(),np.abs(ell_dist(p,g01)).mean()))
    print('hub.json ellipse residuals: g45(v<610) mean %.2f, g50 %.2f, g01 %.2f'%(ell_dist(p0,g45[g45[:,1]<610]).mean(), ell_dist(p0,g50).mean(), ell_dist(p0,g01).mean()))
    np.save(OUT+'/ell_sil.npy', p)
