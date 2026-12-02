import cv2, numpy as np, json
from scipy import ndimage as ndi
from lib import *
im=load()
L=np.load('feat_L.npy')
def ring_points(e,Ls,win=2.5,step=0.25,n=720,mode='edge',polarity=0,minstr=0.6):
    """sample normals of ellipse e; return sub-pixel edge points (max |dL/dn|) or dark-line points (min L)"""
    t=np.linspace(0,2*np.pi,n,endpoint=False)
    cx,cy,a,b,th=e['cx'],e['cy'],e['a'],e['b'],np.deg2rad(e['theta_deg'])
    ct,st=np.cos(t),np.sin(t)
    px=a*ct; py=b*st
    nx=b*ct; ny=a*st; nn=np.hypot(nx,ny); nx/=nn; ny/=nn
    R=np.array([[np.cos(th),-np.sin(th)],[np.sin(th),np.cos(th)]])
    P=np.stack([px,py],1)@R.T+[cx,cy]
    N=np.stack([nx,ny],1)@R.T
    offs=np.arange(-win-1,win+1+1e-6,step)
    S=P[:,None,:]+offs[None,:,None]*N[:,None,:]
    prof=cubic(Ls,S.reshape(-1,2)).reshape(n,len(offs))
    if mode=='edge':
        g=np.gradient(prof,step,axis=1)
        if polarity>0: sc=g
        elif polarity<0: sc=-g
        else: sc=np.abs(g)
    else:
        # dark line: negative of L minus local baseline
        base=ndi.uniform_filter1d(prof,size=int(4/step),axis=1,mode='nearest')
        sc=-(prof-base) if mode=='dark' else (prof-base)
    sel=np.abs(offs)<=win
    sci=np.where(sel[None,:],sc,-1e9)
    k=np.clip(np.argmax(sci,1),1,len(offs)-2)
    idx=np.arange(n)
    y0,y1,y2=sc[idx,k-1],sc[idx,k],sc[idx,k+1]
    den=y0-2*y1+y2
    sub=np.clip(np.where(np.abs(den)>1e-9,0.5*(y0-y2)/den,0),-1,1)
    d=offs[k]+sub*step
    strength=y1
    # reject maxima at window border (not a true local max) and weak
    ok=(np.abs(offs[k])<win-1e-6)&(strength>minstr)&(y1>=y0)&(y1>=y2)
    pts=P+d[:,None]*N
    return pts,ok,strength,np.rad2deg(t),d
def fit_ring(guess,sigma=0.8,win=2.5,mode='edge',polarity=0,minstr=0.6,exclude=None,iters=5,trim=2.5,verbose=True,name=''):
    Ls=cv2.GaussianBlur(L,(0,0),sigma)
    e=dict(guess)
    for it in range(iters):
        w=win if it<2 else max(1.5,win*0.7)
        pts,ok,strength,tdeg,d=ring_points(e,Ls,win=w,mode=mode,polarity=polarity,minstr=minstr)
        if exclude is not None:
            ang=np.rad2deg(np.arctan2(pts[:,1]-e['cy'],pts[:,0]-e['cx']))%360
            for a0,a1 in exclude:
                if a0<=a1: ok&=~((ang>=a0)&(ang<=a1))
                else: ok&=~((ang>=a0)|(ang<=a1))
        p=pts[ok]
        if len(p)<30: 
            print(name,'too few points',len(p)); break
        for _ in range(3):
            e2,rms=fit_ellipse(p)
            r=ell_dist(p,e2)
            s=1.4826*np.median(np.abs(r-np.median(r)))+1e-6
            keep=np.abs(r)<max(trim*s,0.35)
            if keep.all(): break
            p=p[keep]
        e=e2
    r=ell_dist(p,e)
    out=dict(e); out.update(n_points=int(len(p)),rms_px=float(np.sqrt(np.mean(r**2))),arc_coverage_deg=arc_coverage(p,e))
    if verbose: print(name,{k:round(v,2) if isinstance(v,float) else v for k,v in out.items()})
    return out,p
if __name__=='__main__':
    guesses={
     'C':dict(cx=393,cy=355,a=88,b=80,theta_deg=0),
     'D':dict(cx=393,cy=356.5,a=81,b=73.5,theta_deg=0),
     'E':dict(cx=397,cy=358.5,a=49,b=42.5,theta_deg=0),
     'F':dict(cx=395,cy=355,a=40.5,b=34,theta_deg=0),
     'bore':dict(cx=394,cy=349.5,a=11.5,b=9,theta_deg=0),
    }
    fits={};pts={}
    for k,g in guesses.items():
        fits[k],pts[k]=fit_ring(g,name=k,win=2.5 if k!='bore' else 2.0)
    from zoomc import zoom
    x0,y0,x1,y1=255,225,545,525
    cv=up(im,x0,y0,x1,y1,4)
    cols={'C':(0,0,255),'D':(0,255,0),'E':(255,0,0),'F':(0,255,255),'bore':(255,0,255)}
    for k in fits:
        draw_ellipse(cv,fits[k],x0,y0,4,cols[k],1)
        draw_pts(cv,pts[k],x0,y0,4,cols[k],1)
    cv2.imwrite('z_hub_fit0.png',cv)
