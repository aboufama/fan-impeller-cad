# Hub outline model: surface of revolution (cylinder wall + rounded shoulder) silhouette = envelope of projected parallels.
import json, numpy as np, pickle
from scipy.optimize import least_squares
from verify_lib import *
from verify_ell import *
from verify_pose import *
def profile(Ro, rho, h, draft=0.0, nf=25, nw=25):
    # returns arrays (r,z) of parallels: fillet from top face to wall, then wall to rim. draft = extra radius at the rim (rim radius = Ro+draft)
    ps=np.linspace(0,np.pi/2,nf)               # 0 at wall tangent, pi/2 at top
    rf=Ro-rho*(1-np.cos(ps)); zf=-rho*(1-np.sin(ps))
    zw=np.linspace(-rho,-h,nw); rw=Ro+draft*(zw+rho)/(-h+rho)
    return np.r_[rf,rw],np.r_[zf,zw]
def envelope_radius(f,R,t,rs,zs,c,angles):
    """max distance from image point c along rays at 'angles' (rad) over all projected parallels."""
    best=np.zeros(len(angles))
    d=np.stack([np.cos(angles),np.sin(angles)],1)
    for r,z in zip(rs,zs):
        e=circle_ellipse(f,R,t,r,z)
        th=np.deg2rad(e['theta_deg']); cc,ss=np.cos(th),np.sin(th)
        # ray: c + s d ; ellipse eq in its frame
        ox=(c[0]-e['cx'])*cc+(c[1]-e['cy'])*ss; oy=-(c[0]-e['cx'])*ss+(c[1]-e['cy'])*cc
        dx=d[:,0]*cc+d[:,1]*ss; dy=-d[:,0]*ss+d[:,1]*cc
        A=(dx/e['a'])**2+(dy/e['b'])**2; B=2*(ox*dx/e['a']**2+oy*dy/e['b']**2); C=(ox/e['a'])**2+(oy/e['b'])**2-1
        disc=B*B-4*A*C
        s=np.where(disc>=0,(-B+np.sqrt(np.maximum(disc,0)))/(2*A),0)
        best=np.maximum(best,s)
    return best
