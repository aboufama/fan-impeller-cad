import cv2, numpy as np, json
PHOTO='/home/user/fan-cad/photos/02.png'
def load():
    return cv2.imread(PHOTO)
def up(img,x0,y0,x1,y1,s,interp=cv2.INTER_LANCZOS4):
    c=img[y0:y1,x0:x1]
    return cv2.resize(c,None,fx=s,fy=s,interpolation=interp)
def tx(pts,x0,y0,s):
    """full-res pixel-centre coords -> upscaled crop coords (pixel-centre convention)"""
    p=np.asarray(pts,float)
    return (p-[x0,y0]+0.5)*s-0.5
def draw_poly(canvas,pts,x0,y0,s,color,closed=False,thick=1):
    p=tx(pts,x0,y0,s)
    q=np.round(p*16).astype(np.int32).reshape(-1,1,2)
    cv2.polylines(canvas,[q],closed,color,thick,cv2.LINE_AA,shift=4)
def draw_pts(canvas,pts,x0,y0,s,color,r=2):
    p=tx(pts,x0,y0,s)
    for a,b in p:
        cv2.circle(canvas,(int(round(a*16)),int(round(b*16))),r*16,color,-1,cv2.LINE_AA,shift=4)
def draw_ellipse(canvas,e,x0,y0,s,color,thick=1,n=720):
    t=np.linspace(0,2*np.pi,n,endpoint=False)
    pts=ell_pts(e,t)
    draw_poly(canvas,pts,x0,y0,s,color,True,thick)
def ell_pts(e,t):
    cx,cy,a,b,th=e['cx'],e['cy'],e['a'],e['b'],np.deg2rad(e['theta_deg'])
    x=a*np.cos(t); y=b*np.sin(t)
    return np.stack([cx+x*np.cos(th)-y*np.sin(th), cy+x*np.sin(th)+y*np.cos(th)],1)
def bilinear(img,pts):
    """img HxW or HxWxC float; pts Nx2 (u,v)"""
    from scipy.ndimage import map_coordinates
    pts=np.asarray(pts,float)
    if img.ndim==2:
        return map_coordinates(img,[pts[:,1],pts[:,0]],order=1,mode='nearest')
    return np.stack([map_coordinates(img[...,k],[pts[:,1],pts[:,0]],order=1,mode='nearest') for k in range(img.shape[2])],1)
def cubic(img,pts):
    from scipy.ndimage import map_coordinates
    pts=np.asarray(pts,float)
    if img.ndim==2:
        return map_coordinates(img,[pts[:,1],pts[:,0]],order=3,mode='nearest')
    return np.stack([map_coordinates(img[...,k],[pts[:,1],pts[:,0]],order=3,mode='nearest') for k in range(img.shape[2])],1)
def resample_closed(pts,spacing=1.0):
    pts=np.asarray(pts,float)
    d=np.r_[0,np.cumsum(np.hypot(*np.diff(np.vstack([pts,pts[:1]]),axis=0).T))]
    n=int(round(d[-1]/spacing))
    t=np.linspace(0,d[-1],n,endpoint=False)
    pp=np.vstack([pts,pts[:1]])
    return np.stack([np.interp(t,d,pp[:,0]),np.interp(t,d,pp[:,1])],1)
def resample_open(pts,spacing=1.0):
    pts=np.asarray(pts,float)
    d=np.r_[0,np.cumsum(np.hypot(*np.diff(pts,axis=0).T))]
    n=max(2,int(round(d[-1]/spacing))+1)
    t=np.linspace(0,d[-1],n)
    return np.stack([np.interp(t,d,pts[:,0]),np.interp(t,d,pts[:,1])],1)
def polylen(pts):
    pts=np.asarray(pts,float)
    return float(np.hypot(*np.diff(pts,axis=0).T).sum())
def normals_closed(pts,k=3):
    """outward normals for a closed contour (orientation determined by signed area)"""
    p=np.asarray(pts,float)
    t=np.roll(p,-k,0)-np.roll(p,k,0)
    t/=np.maximum(np.hypot(t[:,0],t[:,1]),1e-9)[:,None]
    n=np.stack([t[:,1],-t[:,0]],1)
    area=0.5*np.sum(p[:,0]*np.roll(p[:,1],-1)-np.roll(p[:,0],-1)*p[:,1])
    if area<0: n=-n   # in image coords (v down) positive shoelace area = clockwise on screen; n=(ty,-tx) points outward for area>0
    return n
def fit_ellipse(pts):
    """Direct least squares + geometric refinement. returns dict cx,cy,a,b,theta_deg and rms"""
    from scipy.optimize import least_squares
    pts=np.asarray(pts,float)
    (cx,cy),(d1,d2),ang=cv2.fitEllipse(pts.astype(np.float32).reshape(-1,1,2))
    a,b=d1/2,d2/2; th=np.deg2rad(ang)
    if b>a: a,b=b,a; th+=np.pi/2
    def resid(p):
        return ell_dist(pts,dict(cx=p[0],cy=p[1],a=p[2],b=p[3],theta_deg=np.rad2deg(p[4])))
    r=least_squares(resid,[cx,cy,a,b,th],method='lm')
    cx,cy,a,b,th=r.x
    a,b=abs(a),abs(b)
    if b>a: a,b=b,a; th+=np.pi/2
    thd=np.rad2deg(th)
    thd=(thd+90)%180-90
    if thd<=-90: thd+=180
    e=dict(cx=float(cx),cy=float(cy),a=float(a),b=float(b),theta_deg=float(thd))
    d=ell_dist(pts,e)
    return e,float(np.sqrt(np.mean(d**2)))
def ell_dist(pts,e,it=8):
    """signed approx orthogonal distance of points to ellipse (positive outside)"""
    cx,cy,a,b,th=e['cx'],e['cy'],e['a'],e['b'],np.deg2rad(e['theta_deg'])
    c,s=np.cos(th),np.sin(th)
    x=(pts[:,0]-cx)*c+(pts[:,1]-cy)*s
    y=-(pts[:,0]-cx)*s+(pts[:,1]-cy)*c
    t=np.arctan2(y*a,x*b)
    for _ in range(it):
        ex=a*np.cos(t); ey=b*np.sin(t)
        # Newton step on closest point parameter
        dx=x-ex; dy=y-ey
        f=dx*(-a*np.sin(t))+dy*(b*np.cos(t))
        df=-(a*np.sin(t))**2-(b*np.cos(t))**2 + dx*(-a*np.cos(t))+dy*(-b*np.sin(t))
        t=t-f/np.where(np.abs(df)<1e-9,1e-9,df)
    ex=a*np.cos(t); ey=b*np.sin(t)
    d=np.hypot(x-ex,y-ey)
    inside=(x/a)**2+(y/b)**2<1
    return np.where(inside,-d,d)
def arc_coverage(pts,e,binw=5):
    cx,cy,a,b,th=e['cx'],e['cy'],e['a'],e['b'],np.deg2rad(e['theta_deg'])
    c,s=np.cos(th),np.sin(th)
    x=(pts[:,0]-cx)*c+(pts[:,1]-cy)*s
    y=-(pts[:,0]-cx)*s+(pts[:,1]-cy)*c
    t=np.rad2deg(np.arctan2(y/b,x/a))%360
    h=np.histogram(t,bins=np.arange(0,360+binw,binw))[0]
    return float((h>0).sum()*binw)
def jdump(obj,path):
    def conv(o):
        if isinstance(o,(np.floating,)): return float(o)
        if isinstance(o,(np.integer,)): return int(o)
        if isinstance(o,np.ndarray): return o.tolist()
        raise TypeError(type(o))
    with open(path,'w') as f: json.dump(obj,f,default=conv,indent=1)
