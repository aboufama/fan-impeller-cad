import numpy as np
from scipy.optimize import least_squares
W,H=800,1124
CX0,CY0=(W-1)/2,(H-1)/2
def frame(a,b):
    """axis n from two angles: tilt a about camera X then b about camera Y, starting at (0,0,-1)"""
    n=np.array([np.sin(b)*np.cos(a), np.sin(a), -np.cos(a)*np.cos(b)])
    ex=np.array([1.0,0,0]); ex=ex-(ex@n)*n; ex/=np.linalg.norm(ex)
    ey=np.cross(n,ex)
    return ex,ey,n
def project(X,f):
    return np.stack([f*X[:,0]/X[:,2]+CX0, f*X[:,1]/X[:,2]+CY0],1)
def rays(p,f):
    p=np.atleast_2d(p)
    return np.stack([(p[:,0]-CX0)/f,(p[:,1]-CY0)/f,np.ones(len(p))],1)
def backproject(p,f,pose,z=0.0):
    """image points -> fan-frame (x,y) on plane z (fan units)"""
    ex,ey,n,t=pose
    d=rays(p,f)
    lam=((t+z*n)@n)/(d@n)
    X=d*lam[:,None]
    q=X-t
    return np.stack([q@ex,q@ey],1), X
def circle_resid(p,f,pose,r,z):
    ex,ey,n,t=pose
    xy,X=backproject(p,f,pose,z)
    rho=np.hypot(xy[:,0],xy[:,1])
    Xc=t+z*n+(r/rho)[:,None]*(xy[:,0:1]*ex+xy[:,1:2]*ey)
    pc=project(Xc,f)
    return np.sign(rho-r)*np.hypot(*(p-pc).T)
def circle_pts(f,pose,r,z,nphi=720):
    ex,ey,n,t=pose
    ph=np.linspace(0,2*np.pi,nphi,endpoint=False)
    X=t+z*n+r*np.cos(ph)[:,None]*ex+r*np.sin(ph)[:,None]*ey
    return project(X,f)
def fit_pose(f,pts,init_tilt_dir=(-0.317,-0.948),tilt_deg=26.6,aC=90.86,cC=(395.18,356.18)):
    """pts: dict name->Nx2. 'C' is the gauge circle r=1,z=0. others free (r,z)."""
    names=[k for k in pts if k!='C']
    s=np.sin(np.deg2rad(tilt_deg)); 
    n0=np.array([init_tilt_dir[0]*s,init_tilt_dir[1]*s,-np.cos(np.deg2rad(tilt_deg))])
    a0=np.arcsin(n0[1]); b0=np.arctan2(n0[0],-n0[2])
    tz=f/aC
    x0=[a0,b0,(cC[0]-CX0)*tz/f,(cC[1]-CY0)*tz/f,tz]
    for k in names: x0+=[1.0,0.0]
    init_r={'D':84.08/aC,'E':48.15/aC,'F':40.35/aC}
    for i,k in enumerate(names): x0[5+2*i]=init_r.get(k,1.0)
    def unpack(x):
        ex,ey,n=frame(x[0],x[1]); t=np.array(x[2:5]); pose=(ex,ey,n,t)
        circ={'C':(1.0,0.0)}
        for i,k in enumerate(names): circ[k]=(x[5+2*i],x[6+2*i])
        return pose,circ
    def res(x):
        pose,circ=unpack(x)
        return np.concatenate([circle_resid(pts[k],f,pose,*circ[k]) for k in pts])
    sol=least_squares(res,x0,method='lm')
    pose,circ=unpack(sol.x)
    rms={k:float(np.sqrt(np.mean(circle_resid(pts[k],f,pose,*circ[k])**2))) for k in pts}
    return pose,circ,rms,sol
def fit_circle_fixed_pose(f,pose,p,r0,z0,fix_r=None):
    if fix_r is None:
        sol=least_squares(lambda x:circle_resid(p,f,pose,x[0],x[1]),[r0,z0],loss='soft_l1',f_scale=0.5)
        r,z=sol.x
    else:
        sol=least_squares(lambda x:circle_resid(p,f,pose,fix_r,x[0]),[z0],loss='soft_l1',f_scale=0.5)
        r,z=fix_r,sol.x[0]
    rr=circle_resid(p,f,pose,r,z)
    return float(r),float(z),float(np.sqrt(np.mean(rr**2)))
