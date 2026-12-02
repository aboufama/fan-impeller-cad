# Independent perspective fit of coaxial hub circles (own implementation).
import json, numpy as np, cv2, pickle
from scipy.optimize import least_squares
from verify_lib import *
from verify_ell import *
W,H=800,1124; PP=np.array([(W-1)/2,(H-1)/2])
def rot_axis(ax,ay):
    # rotation taking fan Z axis to direction given by two angles (rotation about camera x then y), no spin about Z
    cx,sx=np.cos(ax),np.sin(ax); cy,sy=np.cos(ay),np.sin(ay)
    Rx=np.array([[1,0,0],[0,cx,-sx],[0,sx,cx]]); Ry=np.array([[cy,0,sy],[0,1,0],[-sy,0,cy]])
    return Ry@Rx
def circle_ellipse(f,R,t,r,z):
    K=np.array([[f,0,PP[0]],[0,f,PP[1]],[0,0,1]])
    Hm=K@np.column_stack([R[:,0],R[:,1],z*R[:,2]+t])
    Hi=np.linalg.inv(Hm)
    C=Hi.T@np.diag([1,1,-r*r])@Hi
    A,B,Cc,Dq,E,Fq=C[0,0],2*C[0,1],C[1,1],2*C[0,2],2*C[1,2],C[2,2]
    if A<0: A,B,Cc,Dq,E,Fq=-A,-B,-Cc,-Dq,-E,-Fq
    return conic_to_ellipse(A,B,Cc,Dq,E,Fq)
def project(f,R,t,X):
    Xc=X@R.T+t
    return f*Xc[:,:2]/Xc[:,2:3]+PP
def backproject_to_plane(f,R,t,uv,z):
    # intersect viewing rays with the fan-frame plane Z=z ; returns fan-frame XYZ
    d=np.column_stack([(uv-PP)/f,np.ones(len(uv))])     # camera-frame ray dirs
    n=R[:,2]                                            # plane normal in camera frame
    # plane: n.(Xc - t) = z
    s=(z+n@t)/(d@n)
    Xc=d*s[:,None]
    return (Xc-t)@R
def fit_pose(f, sets, names, x0=None, fix_z=None, verbose=False):
    """sets: dict name->pts ; first name is the gauge circle (radius 1, z=0)."""
    n=len(names)
    def unpack(v):
        R=rot_axis(v[0],v[1]); t=v[2:5]
        r=np.r_[1.0,v[5:5+n-1]]; z=np.r_[0.0,v[5+n-1:5+2*(n-1)]]
        return R,t,r,z
    def resid(v):
        R,t,r,z=unpack(v); out=[]
        for i,nm in enumerate(names):
            e=circle_ellipse(f,R,t,r[i],z[i])
            out.append(ell_dist(sets[nm],e)[0])
        return np.concatenate(out)
    if x0 is None:
        x0=np.r_[np.deg2rad(155),np.deg2rad(-8),0.0,-2.2,12.0,[0.93,0.53,0.44][:n-1],[-0.06,-0.07,0.07][:n-1]]
    best=None
    for ax0 in ([x0[0]] if x0 is not None and len(x0)>5 else []):
        pass
    r=least_squares(resid,x0,loss='soft_l1',f_scale=0.4,x_scale='jac',max_nfev=400)
    R,t,rr,zz=unpack(r.x)
    res=resid(r.x)
    return dict(f=f,R=R,t=t,r=rr,z=zz,x=r.x,cost=float(r.cost),rms=float(np.sqrt(np.mean(res**2))),res=res)
