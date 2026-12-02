"""Shared helpers for the photo 10 / 11 strip traces (p10_*, p11_*)."""
import cv2, numpy as np
from scipy import ndimage as ndi
from scipy.interpolate import UnivariateSpline, LSQUnivariateSpline, CubicSpline
cv2.setNumThreads(1)
P='/home/user/fan-cad/photos/'
O='/home/user/fan-cad/work/profiles/'

# hand-seeded initial centre lines (u,v), ordered fingers -> free end, read off 7x zoom crops
SEED={'10':[(414,530),(416,560),(424,600),(436,640),(452,680),(469,720),(493,760),(508,800),(514,840),(516,880),(514,920),(509,940)],
      '11':[(532,612),(534,640),(540,680),(550,720),(570,760),(591,800),(608,840),(621,880),(629,920),(630,960),(629,1000),(622,1025)]}

def load(name):
    bgr=cv2.imread(P+name+'.png')
    lab=cv2.cvtColor(bgr.astype(np.float32)/255.,cv2.COLOR_BGR2Lab)
    L=lab[...,0]; a=lab[...,1]; b=lab[...,2]
    C=np.sqrt(a*a+b*b)
    return bgr,L,a,b,C

def smooth_polyline(pts,step=0.5,ext=(0,0)):
    """parametric cubic spline through seed points, resampled at 'step' px arclength; ext = px to extrapolate
    linearly (before, after)."""
    pts=np.asarray(pts,float)
    d=np.r_[0,np.cumsum(np.hypot(*np.diff(pts,axis=0).T))]
    cs=CubicSpline(d,pts,bc_type='natural')
    s=np.arange(0,d[-1]+1e-9,step/4)
    c=cs(s)
    d2=np.r_[0,np.cumsum(np.hypot(*np.diff(c,axis=0).T))]
    s2=np.arange(0,d2[-1]+1e-9,step)
    c=np.c_[np.interp(s2,d2,c[:,0]),np.interp(s2,d2,c[:,1])]
    if ext[0]>0:
        t=c[0]-c[4]; t/=np.linalg.norm(t)
        c=np.vstack([c[0]+np.outer(np.arange(int(ext[0]/step),0,-1)*step,t),c])
    if ext[1]>0:
        t=c[-1]-c[-5]; t/=np.linalg.norm(t)
        c=np.vstack([c,c[-1]+np.outer(np.arange(1,int(ext[1]/step)+1)*step,t)])
    return c

def resample(c,step=0.5):
    c=np.asarray(c,float)
    d=np.r_[0,np.cumsum(np.hypot(*np.diff(c,axis=0).T))]
    s=np.arange(0,d[-1]+1e-9,step)
    return np.c_[np.interp(s,d,c[:,0]),np.interp(s,d,c[:,1])]

def tangents_normals(c,sm=6):
    t=np.gradient(c,axis=0)
    t=np.c_[ndi.gaussian_filter1d(t[:,0],sm,mode='nearest'),ndi.gaussian_filter1d(t[:,1],sm,mode='nearest')]
    t/=np.linalg.norm(t,axis=1)[:,None]
    n=np.c_[-t[:,1],t[:,0]]      # tangent rotated +90 deg (u toward v)
    return t,n

def straighten(img,c,n,half=30,dn=0.25,order=1):
    offs=np.arange(-half,half+1e-9,dn)
    U=c[:,0,None]+n[:,0,None]*offs[None,:]
    V=c[:,1,None]+n[:,1,None]*offs[None,:]
    if img.ndim==2:
        return ndi.map_coordinates(img,[V,U],order=order,mode='nearest'),offs
    return np.dstack([ndi.map_coordinates(img[...,k],[V,U],order=order,mode='nearest') for k in range(img.shape[2])]),offs

def dp_path(cost,max_step=1,pen=0.0):
    """min-cost path through rows of cost (ns,no), |step|<=max_step per row, pen per unit step."""
    ns,no=cost.shape
    acc=np.empty((ns,no)); bk=np.zeros((ns,no),np.int32)
    acc[0]=cost[0]
    idx=np.arange(no)
    for i in range(1,ns):
        best=np.full(no,np.inf); arg=np.zeros(no,np.int32)
        for d in range(-max_step,max_step+1):
            sh=np.full(no,np.inf)
            if d>0: sh[d:]=acc[i-1][:-d]
            elif d<0: sh[:d]=acc[i-1][-d:]
            else: sh=acc[i-1].copy()
            sh=sh+pen*abs(d)
            m=sh<best; best[m]=sh[m]; arg[m]=(idx-d)[m]
        acc[i]=best+cost[i]; bk[i]=arg
    p=np.zeros(ns,np.int32); p[-1]=np.argmin(acc[-1])
    for i in range(ns-1,0,-1): p[i-1]=bk[i][p[i]]
    return p

def crop_up(bgr,x0,y0,x1,y1,s):
    return cv2.resize(bgr[y0:y1,x0:x1],None,fx=s,fy=s,interpolation=cv2.INTER_LANCZOS4)

def draw_poly(img,pts,x0,y0,s,color,th=1):
    p=np.round(((np.asarray(pts,float)-[x0,y0])+0.5)*s-0.5).astype(np.int32).reshape(-1,1,2)
    cv2.polylines(img,[p],False,color,th,cv2.LINE_AA)

def ticks(c,x0,y0,x1,y1,s,step=10,lab=50):
    for x in range((x0//step+1)*step,x1,step):
        X=int(round((x-x0)*s)); cv2.line(c,(X,0),(X,6 if x%lab else 16),(0,0,255),1)
        if x%lab==0: cv2.putText(c,str(x),(X+2,28),cv2.FONT_HERSHEY_SIMPLEX,0.45,(0,0,255),1)
    for y in range((y0//step+1)*step,y1,step):
        Y=int(round((y-y0)*s)); cv2.line(c,(0,Y),(6 if y%lab else 16,Y),(0,0,255),1)
        if y%lab==0: cv2.putText(c,str(y),(18,Y+4),cv2.FONT_HERSHEY_SIMPLEX,0.45,(0,0,255),1)
    return c
