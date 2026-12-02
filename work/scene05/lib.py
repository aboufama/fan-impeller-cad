import cv2, numpy as np
from scipy import ndimage as ndi
PHOTO='/home/user/fan-cad/photos/05.png'
def load():
    im=cv2.imread(PHOTO)
    lab=cv2.cvtColor(im,cv2.COLOR_BGR2LAB).astype(np.float32)
    L=lab[...,0]*100/255; a=lab[...,1]-128; b=lab[...,2]-128
    return im,L,np.hypot(a,b)
def bilin(img,u,v):
    """bilinear sample img at float (u,v) arrays"""
    return ndi.map_coordinates(img,[np.asarray(v),np.asarray(u)],order=1,mode='nearest')
def cubic(img,u,v):
    return ndi.map_coordinates(img,[np.asarray(v),np.asarray(u)],order=3,mode='nearest')
def resample_closed(P,step=1.0):
    P=np.asarray(P,float)
    Q=np.vstack([P,P[:1]])
    d=np.hypot(*np.diff(Q,axis=0).T); s=np.r_[0,np.cumsum(d)]
    n=max(8,int(round(s[-1]/step)))
    t=np.linspace(0,s[-1],n,endpoint=False)
    return np.c_[np.interp(t,s,Q[:,0]),np.interp(t,s,Q[:,1])]
def resample_open(P,step=1.0):
    P=np.asarray(P,float)
    d=np.hypot(*np.diff(P,axis=0).T); s=np.r_[0,np.cumsum(d)]
    n=max(2,int(round(s[-1]/step))+1)
    t=np.linspace(0,s[-1],n)
    return np.c_[np.interp(t,s,P[:,0]),np.interp(t,s,P[:,1])]
def smooth_closed(P,sig):
    return np.c_[ndi.gaussian_filter1d(P[:,0],sig,mode='wrap'),ndi.gaussian_filter1d(P[:,1],sig,mode='wrap')]
def normals_closed(P,sig=2.0):
    Ps=smooth_closed(P,sig)
    T=np.roll(Ps,-1,0)-np.roll(Ps,1,0)
    T/=np.maximum(np.hypot(T[:,0],T[:,1])[:,None],1e-9)
    return np.c_[T[:,1],-T[:,0]]   # for a contour that runs clockwise on screen (u right, v down) this points outward... caller must check sign
def mask_outer_contour(m):
    cn,_=cv2.findContours(m.astype(np.uint8),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)
    c=max(cn,key=cv2.contourArea)[:,0,:].astype(float)
    return c
def signed_area(P):
    x,y=P[:,0],P[:,1]
    return 0.5*np.sum(x*np.roll(y,-1)-np.roll(x,-1)*y)
def refine_contour(G,P,search=4.0,sig_n=3.0,step=0.25,inside_brighter=True,smooth_out=1.0,maxshift=None):
    """P closed polyline (N,2) ~1px spacing. G = smoothed scalar image (float32).
    For each point, sample G along outward normal in [-search,search], locate the steepest descent (inside bright -> outside dark)
    with parabolic sub-sample interpolation. Returns refined points, shift (px along normal), edge contrast."""
    P=np.asarray(P,float)
    N=normals_closed(P,sig_n)
    # make normals point outward: positive signed area (in u right, v down coords) => clockwise on screen
    if signed_area(P)<0: N=-N
    # with u right v down, signed_area>0 means the contour runs clockwise on screen; tangent T, outward normal = (T_v,-T_u)
    ts=np.arange(-search,search+1e-6,step)
    U=P[:,0][:,None]+N[:,0][:,None]*ts[None,:]
    V=P[:,1][:,None]+N[:,1][:,None]*ts[None,:]
    S=cubic(G,U,V)
    D=np.gradient(S,step,axis=1)
    if inside_brighter: D=-D
    k=np.argmax(D[:,2:-2],axis=1)+2
    idx=np.arange(len(P))
    y0=D[idx,k-1]; y1=D[idx,k]; y2=D[idx,k+1]
    den=(y0-2*y1+y2); off=np.where(np.abs(den)>1e-9,0.5*(y0-y2)/den,0.0); off=np.clip(off,-1,1)
    sh=ts[k]+off*step
    contrast=y1
    return P+N*sh[:,None], sh, contrast, N
