"""Sub-pixel edge (Canny-type) and line (Steger-type) candidate extraction inside the eroded fan mask."""
import sys; sys.path.insert(0,'/home/user/fan-cad/work/edges02')
from lib import *
from scipy import ndimage as ndi
img=load(); mask=load_mask()
L,a,b=Lchan(img)
er=cv2.erode(mask,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(5,5)))   # ~2 px erosion
np.save('mask_er2.npy',er)

def gauss_derivs(I,s):
    Ix=ndi.gaussian_filter(I,s,order=(0,1)); Iy=ndi.gaussian_filter(I,s,order=(1,0))
    Ixx=ndi.gaussian_filter(I,s,order=(0,2)); Iyy=ndi.gaussian_filter(I,s,order=(2,0)); Ixy=ndi.gaussian_filter(I,s,order=(1,1))
    return Ix,Iy,Ixx,Iyy,Ixy

def nms_edges(I,s,lo,hi,valid):
    Ix,Iy,_,_,_=gauss_derivs(I,s)
    g=np.hypot(Ix,Iy)
    nx=Ix/np.maximum(g,1e-9); ny=Iy/np.maximum(g,1e-9)
    H,W=I.shape
    yy,xx=np.mgrid[0:H,0:W].astype(np.float32)
    gp=cv2.remap(g.astype(np.float32),(xx+nx).astype(np.float32),(yy+ny).astype(np.float32),cv2.INTER_LINEAR)
    gm=cv2.remap(g.astype(np.float32),(xx-nx).astype(np.float32),(yy-ny).astype(np.float32),cv2.INTER_LINEAR)
    peak=(g>=gp)&(g>gm)&(g>lo)&(valid>0)
    # sub-pixel offset along normal
    den=gp-2*g+gm
    off=np.where(np.abs(den)>1e-9,0.5*(gm-gp)/den,0.0); off=np.clip(off,-0.6,0.6)
    # hysteresis
    lab,n=ndi.label(peak,structure=np.ones((3,3)))
    mx=ndi.maximum(g,lab,index=np.arange(1,n+1))
    keep=np.zeros(n+1,bool); keep[1:]=mx>=hi
    peak=keep[lab]
    return peak,g,nx,ny,off

def thin_chains(peak,minlen=6):
    """split a (roughly 1-px wide) binary mask into ordered pixel chains"""
    from skimage.morphology import skeletonize
    sk=skeletonize(peak)
    k=np.ones((3,3)); k[1,1]=0
    nb=ndi.convolve(sk.astype(np.uint8),k,mode='constant')
    junc=sk&(nb>2)
    sk2=sk&~junc
    lab,n=ndi.label(sk2,structure=np.ones((3,3)))
    chains=[]
    objs=ndi.find_objects(lab)
    for i,sl in enumerate(objs,1):
        sub=(lab[sl]==i)
        ys,xs=np.nonzero(sub)
        if len(ys)<minlen: continue
        pts=set(zip(ys.tolist(),xs.tolist()))
        # find endpoint
        def nbrs(p):
            y,x=p
            return [(y+dy,x+dx) for dy in(-1,0,1) for dx in(-1,0,1) if (dy or dx) and (y+dy,x+dx) in pts]
        ends=[p for p in pts if len(nbrs(p))<=1]
        start=ends[0] if ends else next(iter(pts))
        order=[start]; seen={start}
        cur=start
        while True:
            nn=[q for q in nbrs(cur) if q not in seen]
            if not nn: break
            # prefer 4-neighbours
            nn.sort(key=lambda q:abs(q[0]-cur[0])+abs(q[1]-cur[1]))
            cur=nn[0]; order.append(cur); seen.add(cur)
        if len(order)<minlen: continue
        o=np.array(order); o[:,0]+=sl[0].start; o[:,1]+=sl[1].start
        chains.append(o)   # (row,col)
    return chains

def edge_candidates(I,s,lo,hi,tag,minlen=6):
    peak,g,nx,ny,off=nms_edges(I,s,lo,hi,er)
    ch=thin_chains(peak,minlen)
    out=[]
    for c in ch:
        r,cc=c[:,0],c[:,1]
        u=cc+off[r,cc]*nx[r,cc]; v=r+off[r,cc]*ny[r,cc]
        out.append(dict(kind='edge',src=tag,sigma=s,pts=np.stack([u,v],1),strength=g[r,cc],nx=nx[r,cc],ny=ny[r,cc]))
    return out

def line_candidates(I,s,lo,hi,tag,minlen=6,dark=True):
    """Steger: ridge/valley points where the first directional derivative along the principal curvature direction vanishes within the pixel."""
    Ix,Iy,Ixx,Iyy,Ixy=gauss_derivs(I,s)
    # eigen decomposition of Hessian
    tmp=np.sqrt(((Ixx-Iyy)/2)**2+Ixy**2)
    l1=(Ixx+Iyy)/2+tmp; l2=(Ixx+Iyy)/2-tmp
    if dark: lam=l1   # valley: large positive curvature
    else: lam=-l2
    # eigenvector for the selected eigenvalue
    ev=l1 if dark else l2
    vx=Ixy; vy=ev-Ixx
    small=(np.abs(vx)+np.abs(vy))<1e-9
    vx=np.where(small,1.0,vx); vy=np.where(small,0.0,vy)
    nrm=np.hypot(vx,vy); vx/=nrm; vy/=nrm
    d1=Ix*vx+Iy*vy
    d2=Ixx*vx*vx+2*Ixy*vx*vy+Iyy*vy*vy
    t=-d1/np.where(np.abs(d2)>1e-9,d2,1e-9)
    px=t*vx; py=t*vy
    inside=(np.abs(px)<=0.6)&(np.abs(py)<=0.6)
    strength=lam*s*s   # scale-normalised
    peak=inside&(strength>lo)&(er>0)
    lab,n=ndi.label(peak,structure=np.ones((3,3)))
    if n==0: return []
    mx=ndi.maximum(strength,lab,index=np.arange(1,n+1))
    keep=np.zeros(n+1,bool); keep[1:]=mx>=hi
    peak=keep[lab]
    ch=thin_chains(peak,minlen)
    out=[]
    for c in ch:
        r,cc=c[:,0],c[:,1]
        out.append(dict(kind='dark_line' if dark else 'bright_line',src=tag,sigma=s,pts=np.stack([cc+px[r,cc],r+py[r,cc]],1),strength=strength[r,cc],nx=vx[r,cc],ny=vy[r,cc]))
    return out

# local contrast normalised L
bl=cv2.GaussianBlur(L,(0,0),8); sd=np.sqrt(cv2.GaussianBlur((L-bl)**2,(0,0),8))+1.0
Ln=(L-bl)/sd
np.save('Ln.npy',Ln.astype(np.float32))
cands=[]
cands+=edge_candidates(L,1.0,0.45,1.0,'L_s1.0',8)
cands+=edge_candidates(L,2.0,0.25,0.55,'L_s2.0',12)
cands+=edge_candidates(Ln,1.2,0.10,0.22,'Ln_s1.2',10)
cands+=line_candidates(L,1.2,0.5,1.2,'L_s1.2',8,dark=True)
cands+=line_candidates(L,1.2,0.5,1.2,'L_s1.2',8,dark=False)
for i,c in enumerate(cands): c['id']=i
print(len(cands),'candidates')
from collections import Counter
print(Counter((c['kind'],c['src']) for c in cands))
import pickle
with open('cands.pkl.tmp','wb') as f: pickle.dump(cands,f)
os.replace('cands.pkl.tmp','cands.pkl')
