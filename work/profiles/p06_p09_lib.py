"""Shared helpers for the photo 06 / 09 strip traces (p06_*, p09_*)."""
import cv2, numpy as np
from scipy import ndimage as ndi
from scipy.interpolate import UnivariateSpline, LSQUnivariateSpline
P='/home/user/fan-cad/photos/'
O='/home/user/fan-cad/work/profiles/'

def load(name):
    bgr=cv2.imread(P+name)
    lab=cv2.cvtColor(bgr.astype(np.float32)/255.,cv2.COLOR_BGR2Lab)
    L=lab[...,0]; a=lab[...,1]; b=lab[...,2]
    C=np.sqrt(a*a+b*b)
    return bgr,L,a,b,C

def sample(img,pts,order=1):
    """bilinear/cubic sample img at pts (N,2) = (u,v)."""
    return ndi.map_coordinates(img,[pts[:,1],pts[:,0]],order=order,mode='nearest')

def resample_polyline(pts,step):
    pts=np.asarray(pts,float)
    d=np.r_[0,np.cumsum(np.hypot(*np.diff(pts,axis=0).T))]
    s=np.arange(0,d[-1]+1e-9,step)
    return np.c_[np.interp(s,d,pts[:,0]),np.interp(s,d,pts[:,1])],s

def tangents(pts):
    t=np.gradient(pts,axis=0); t/=np.linalg.norm(t,axis=1)[:,None]
    return t

def straighten(img,cl,half,dn=0.25,order=1):
    """Sample img on a curvilinear grid: rows = stations along cl, cols = offset along the normal
    n = (-ty, tx) (i.e. tangent rotated +90deg in image coords u right, v down)."""
    t=tangents(cl); n=np.c_[-t[:,1],t[:,0]]
    offs=np.arange(-half,half+1e-9,dn)
    U=cl[:,0,None]+n[:,0,None]*offs[None,:]
    V=cl[:,1,None]+n[:,1,None]*offs[None,:]
    out=ndi.map_coordinates(img,[V,U],order=order,mode='nearest')
    return out,offs,n

def crop_up(bgr,x0,y0,x1,y1,s):
    c=bgr[y0:y1,x0:x1]
    return cv2.resize(c,None,fx=s,fy=s,interpolation=cv2.INTER_LANCZOS4)

def draw_poly(img,pts,x0,y0,s,color,th=1,closed=False):
    p=np.round((np.asarray(pts)-[x0,y0]+0.5)*s-0.5).astype(np.int32).reshape(-1,1,2)
    cv2.polylines(img,[p],closed,color,th,cv2.LINE_AA)

def grid(c,x0,y0,x1,y1,s,step=10,lab=50):
    for x in range((x0//step+1)*step,x1,step):
        X=int(round((x-x0)*s)); cv2.line(c,(X,0),(X,8 if x%lab else 18),(0,0,255),1)
        if x%lab==0: cv2.putText(c,str(x),(X+2,30),cv2.FONT_HERSHEY_SIMPLEX,0.45,(0,0,255),1)
    for y in range((y0//step+1)*step,y1,step):
        Y=int(round((y-y0)*s)); cv2.line(c,(0,Y),(8 if y%lab else 18,Y),(0,0,255),1)
        if y%lab==0: cv2.putText(c,str(y),(20,Y+4),cv2.FONT_HERSHEY_SIMPLEX,0.45,(0,0,255),1)
    return c
