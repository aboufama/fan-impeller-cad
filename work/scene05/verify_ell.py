"""Independent hub-ellipse audit: polar unwrap about the hub centre, radial gradient extrema along rays,
robust direct ellipse fit (RANSAC on the algebraic fit + geometric refinement)."""
from verify_edge import *
from scipy.ndimage import gaussian_filter
from scipy.optimize import least_squares

C0 = np.array([499.5, 468.5])   # unwrap centre (close to the recess floor centre)
DR = 0.25; DPHI = 0.5; RMAX = 170.0
def polar(I, c=C0, rmax=RMAX):
    r = np.arange(0, rmax, DR); ph = np.deg2rad(np.arange(0,360,DPHI))
    X = c[0] + r[:,None]*np.cos(ph)[None]; Y = c[1] + r[:,None]*np.sin(ph)[None]
    return map_coordinates(I, [Y,X], order=3, mode='nearest'), r, ph

def ell_pts(e, n=720):
    t = np.linspace(0,2*np.pi,n,endpoint=False); th = np.deg2rad(e['theta_deg'])
    x = e['cx']+e['a']*np.cos(t)*np.cos(th)-e['b']*np.sin(t)*np.sin(th)
    y = e['cy']+e['a']*np.cos(t)*np.sin(th)+e['b']*np.sin(t)*np.cos(th)
    return np.c_[x,y]
def ell_radius_about(e, ph, c=C0):
    """radius from c at which the ray with direction ph meets ellipse e"""
    th = np.deg2rad(e['theta_deg']); R = np.array([[np.cos(th),np.sin(th)],[-np.sin(th),np.cos(th)]])
    p0 = R@(c-np.array([e['cx'],e['cy']])); out=[]
    for a in ph:
        d = R@np.array([np.cos(a),np.sin(a)])
        A = (d[0]/e['a'])**2+(d[1]/e['b'])**2; Bq = 2*(p0[0]*d[0]/e['a']**2+p0[1]*d[1]/e['b']**2); Cq = (p0[0]/e['a'])**2+(p0[1]/e['b'])**2-1
        disc = Bq*Bq-4*A*Cq
        out.append((-Bq+np.sqrt(max(disc,0)))/(2*A))
    return np.array(out)

def fit_ellipse_direct(P):
    # Halir & Flusser numerically stable direct least squares fit
    x = P[:,0]; y = P[:,1]; mx,my = x.mean(), y.mean(); x=x-mx; y=y-my
    D1 = np.c_[x*x, x*y, y*y]; D2 = np.c_[x, y, np.ones_like(x)]
    S1 = D1.T@D1; S2 = D1.T@D2; S3 = D2.T@D2
    T = -np.linalg.solve(S3, S2.T); M = S1 + S2@T
    M = np.array([M[2]/2, -M[1], M[0]/2])
    w, v = np.linalg.eig(M); v=np.real(v)
    cond = 4*v[0]*v[2]-v[1]**2
    a1 = v[:, cond>0][:,0]; a = np.r_[a1, T@a1]
    A,B,Cc,Dd,E,F = a
    # to parameters
    den = B*B-4*A*Cc
    cx = (2*Cc*Dd-B*E)/den; cy = (2*A*E-B*Dd)/den
    num = 2*(A*E*E+Cc*Dd*Dd-B*Dd*E+den*F)
    s = np.sqrt((A-Cc)**2+B*B)
    ax1 = -np.sqrt(num*(A+Cc+s))/den; ax2 = -np.sqrt(num*(A+Cc-s))/den
    th = 0.5*np.arctan2(-B, Cc-A)   # direction of axis ax1
    if ax1<ax2: ax1,ax2 = ax2,ax1; th += np.pi/2
    th = (np.rad2deg(th)+90)%180-90
    if th<=-90: th+=180
    return dict(cx=cx+mx, cy=cy+my, a=ax1, b=ax2, theta_deg=th)

def ell_dist(e, P):
    """signed approx geometric distance of points to ellipse (positive outside), via iterative closest point on param"""
    th = np.deg2rad(e['theta_deg']); c,s = np.cos(th),np.sin(th)
    x = (P[:,0]-e['cx'])*c+(P[:,1]-e['cy'])*s; y = -(P[:,0]-e['cx'])*s+(P[:,1]-e['cy'])*c
    t = np.arctan2(y/e['b'], x/e['a'])
    for _ in range(6):
        ex = e['a']*np.cos(t); ey = e['b']*np.sin(t)
        dx = -e['a']*np.sin(t); dy = e['b']*np.cos(t)
        f = (x-ex)*dx+(y-ey)*dy; df = -(dx*dx+dy*dy) + (x-ex)*(-ex)+(y-ey)*(-ey)
        t = t - f/df
    ex = e['a']*np.cos(t); ey = e['b']*np.sin(t)
    d = np.hypot(x-ex,y-ey); sign = np.where((x/e['a'])**2+(y/e['b'])**2>=1, 1, -1)
    return d*sign

def refine(e, P, fix_shape=None, loss='soft_l1', fscale=0.5):
    def unpack(p):
        if fix_shape is None: return dict(cx=p[0],cy=p[1],a=p[2],b=p[3],theta_deg=p[4])
        return dict(cx=p[0],cy=p[1],a=p[2],b=p[2]*fix_shape[0],theta_deg=fix_shape[1])
    p0 = [e['cx'],e['cy'],e['a'],e['b'],e['theta_deg']] if fix_shape is None else [e['cx'],e['cy'],e['a']]
    r = least_squares(lambda p: ell_dist(unpack(p),P), p0, loss=loss, f_scale=fscale)
    o = unpack(r.x)
    if o['a']<o['b']: o['a'],o['b']=o['b'],o['a']; o['theta_deg']+=90
    o['theta_deg'] = (o['theta_deg']+90)%180-90
    # covariance (Gauss-Newton) for uncertainties
    J = r.jac; res = ell_dist(o,P); s2 = (1.4826*np.median(np.abs(res-np.median(res))))**2
    try:
        cov = np.linalg.inv(J.T@J)*s2; o['sigma'] = np.sqrt(np.diag(cov)).tolist()
    except Exception: o['sigma']=None
    return o

def robust_fit(P, iters=300, tol=0.6, seed=0, fix_shape=None):
    rng = np.random.default_rng(seed); best=None; bestn=-1
    for _ in range(iters):
        idx = rng.choice(len(P), 6, replace=False)
        try:
            e = fit_ellipse_direct(P[idx])
            if not np.isfinite([e['a'],e['b']]).all() or e['b']<0.5*e['a'] : continue
            d = np.abs(ell_dist(e,P)); n = (d<tol).sum()
            if n>bestn: bestn=n; best=e
        except Exception: continue
    inl = np.abs(ell_dist(best,P))<tol
    e = fit_ellipse_direct(P[inl])
    for _ in range(3):
        inl = np.abs(ell_dist(e,P))<tol*1.5
        e = refine(e, P[inl], fix_shape=fix_shape)
    d = ell_dist(e,P[inl]); e['rms']=float(np.sqrt(np.mean(d**2))); e['n']=int(inl.sum()); e['n_all']=len(P)
    return e, inl

def ray_edges(Ip, r, ph, r_lo, r_hi, mode, sig_r=1.0, sig_t=1.5, c=C0, min_strength=None):
    """mode: 'rise' (I increases with r), 'drop' (I decreases with r), 'min' (dark line), per-ray extremum inside [r_lo,r_hi]"""
    Is = gaussian_filter1d(Ip, sig_t/DPHI, axis=1, mode='wrap')
    if mode in ('rise','drop'):
        g = gaussian_filter1d(Is, sig_r/DR, axis=0, order=1)
        if mode=='drop': g=-g
        f = g
    else:
        # dark line detector: negative second derivative response
        f = gaussian_filter1d(Is, sig_r/DR, axis=0, order=2)
    out=[]; st=[]
    for j in range(len(ph)):
        m = np.where((r>=r_lo[j])&(r<=r_hi[j]))[0]
        if len(m)<5: out.append(np.nan); st.append(0); continue
        k = m[np.argmax(f[m,j])]
        if k==m[0] or k==m[-1] or f[k,j]<=0: out.append(np.nan); st.append(0); continue
        y0,y1,y2 = f[k-1,j],f[k,j],f[k+1,j]; den=y0-2*y1+y2
        out.append(r[k]+(0.5*(y0-y2)/den*DR if den!=0 else 0)); st.append(y1)
    rr=np.array(out); st=np.array(st)
    P = np.c_[c[0]+rr*np.cos(ph), c[1]+rr*np.sin(ph)]
    return rr, st, P
