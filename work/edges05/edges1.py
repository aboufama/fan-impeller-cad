# sub-pixel Canny-type edge extraction at two scales on L and on LCN(L); saves chains
from lib import *
import numpy as np, cv2, pickle
from scipy import ndimage as ndi
img,lab=load(); L=lab[...,0].astype(np.float64)
H,W=L.shape
M=mask_fan()
Me=cv2.erode(M.astype(np.uint8),cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(5,5)))>0   # ~2 px erosion

def grad(I,s):
    r=int(np.ceil(4*s)); x=np.arange(-r,r+1)
    g=np.exp(-x*x/(2*s*s)); g/=g.sum()
    d=-x*g/(s*s)
    gx=cv2.sepFilter2D(I,cv2.CV_64F,d[::-1].copy(),g)   # correlation -> flip for derivative
    gy=cv2.sepFilter2D(I,cv2.CV_64F,g,d[::-1].copy())
    return gx,gy
def bil(A,x,y):
    return ndi.map_coordinates(A,[y,x],order=1,mode='nearest')
def canny_sub(I,s,lo,hi,mask):
    gx,gy=grad(I,s); mag=np.hypot(gx,gy)
    yy,xx=np.mgrid[0:H,0:W].astype(np.float64)
    nx=gx/(mag+1e-12); ny=gy/(mag+1e-12)
    m1=bil(mag,xx+nx,yy+ny); m2=bil(mag,xx-nx,yy-ny)
    nms=(mag>=m1)&(mag>m2)&(mag>lo)&mask
    den=(m1+m2-2*mag); off=np.where(np.abs(den)>1e-12,0.5*(m2-m1)/den,0.0)  # offset along +n
    off=np.clip(-off* -1,-0.5,0.5)
    # parabola: f(-1)=m2,f(0)=mag,f(1)=m1 -> x*=0.5*(m2-m1)/(m1+m2-2mag)
    sx=xx+off*nx; sy=yy+off*ny
    # hysteresis
    lab_,n=ndi.label(nms,structure=np.ones((3,3)))
    if n==0: return [],mag
    mx=ndi.maximum(mag,lab_,index=np.arange(1,n+1))
    keep=np.zeros(n+1,bool); keep[1:]=mx>hi
    E=keep[lab_]
    return (E,sx,sy,nx,ny,mag)
def chains(E):
    # thin then trace 8-connected chains, splitting at junctions
    from skimage.morphology import thin
    E=thin(E)
    K=np.ones((3,3)); K[1,1]=0
    nb=ndi.convolve(E.astype(int),K,mode='constant')*E
    ys,xs=np.nonzero(E)
    pts=set(zip(ys.tolist(),xs.tolist()))
    visited=set()
    def neigh(p):
        y,x=p
        out=[]
        for dy in (-1,0,1):
            for dx in (-1,0,1):
                if dy==0 and dx==0: continue
                q=(y+dy,x+dx)
                if q in pts: out.append(q)
        return out
    res=[]
    # start from endpoints / junctions
    starts=[p for p in pts if nb[p]!=2]
    def trace(p0,p1):
        ch=[p0,p1]; visited.add((p0,p1)); visited.add((p1,p0))
        prev,cur=p0,p1
        while nb[cur]==2:
            nxt=[q for q in neigh(cur) if q!=prev]
            if not nxt: break
            # prefer 4-neighbour
            q=nxt[0]
            if (cur,q) in visited: break
            visited.add((cur,q)); visited.add((q,cur))
            ch.append(q); prev,cur=cur,q
        return ch
    used=np.zeros_like(E,bool)
    for p in starts:
        for q in neigh(p):
            if (p,q) in visited: continue
            ch=trace(p,q)
            res.append(ch)
            for c in ch: used[c]=True
    # closed loops
    for p in pts:
        if not used[p] and nb[p]==2:
            q=neigh(p)[0]
            ch=trace(p,q)
            res.append(ch)
            for c in ch: used[c]=True
    return res
out={}
Ln=lcn(L,6.0,1.0)
for name,I,s,lo,hi in [('L_s1.0',L,1.0,0.35,0.9),('L_s2.0',L,2.0,0.15,0.4),('N_s1.2',Ln,1.2,0.05,0.12),('N_s2.5',Ln,2.5,0.03,0.07)]:
    E,sx,sy,nx,ny,mag=canny_sub(I,s,lo,hi,Me)
    chs=chains(E)
    polys=[]
    for ch in chs:
        if len(ch)<6: continue
        a=np.array(ch)
        P=np.stack([sx[a[:,0],a[:,1]],sy[a[:,0],a[:,1]]],1)
        N=np.stack([nx[a[:,0],a[:,1]],ny[a[:,0],a[:,1]]],1)
        G=mag[a[:,0],a[:,1]]
        polys.append(dict(P=P,N=N,G=G))
    out[name]=polys
    print(name,len(polys),sum(len(p['P']) for p in polys))
pickle.dump(out,open('chains_raw.pkl','wb'))
