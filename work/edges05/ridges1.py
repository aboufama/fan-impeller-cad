# Steger-type line (ridge/valley) extraction on L at sigma 1.2 and 2.0
from lib import *
import pickle
from scipy import ndimage as ndi
from skimage.morphology import thin
img,lab=load(); L=lab[...,0].astype(np.float64); H,W=L.shape
M=mask_fan()
Me=cv2.erode(M.astype(np.uint8),cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(5,5)))>0
exec(open('chainlib.py').read())
out={}
for s,thr_lo,thr_hi in [(1.2,0.35,0.8),(2.0,0.2,0.45)]:
    Lxx=ndi.gaussian_filter(L,s,order=(0,2)); Lyy=ndi.gaussian_filter(L,s,order=(2,0)); Lxy=ndi.gaussian_filter(L,s,order=(1,1))
    Lx=ndi.gaussian_filter(L,s,order=(0,1)); Ly=ndi.gaussian_filter(L,s,order=(1,0))
    # eigen decomposition
    tr=Lxx+Lyy; df=np.sqrt(((Lxx-Lyy)/2)**2+Lxy**2)
    l1=tr/2+df; l2=tr/2-df   # l1>=l2
    for kind in ('valley','ridge'):
        lam=l1 if kind=='valley' else -l2       # strength (positive)
        ev= l1 if kind=='valley' else l2
        # eigenvector for eigenvalue ev
        nx=Lxy; ny=ev-Lxx
        alt=np.abs(nx)+np.abs(ny)<1e-9
        nx=np.where(alt,ev-Lyy,nx); ny=np.where(alt,Lxy,ny)
        nn=np.hypot(nx,ny)+1e-12; nx/=nn; ny/=nn
        den=(Lxx*nx*nx+2*Lxy*nx*ny+Lyy*ny*ny)
        t=-(Lx*nx+Ly*ny)/np.where(np.abs(den)>1e-9,den,1e-9)
        ok=(np.abs(t*nx)<=0.6)&(np.abs(t*ny)<=0.6)&(lam*s*s>thr_lo)&Me&(lam>1.5*np.abs(np.where(kind=='valley',l2,l1)))
        lab_,n=ndi.label(ok,structure=np.ones((3,3)))
        if n==0: continue
        mx=ndi.maximum(lam*s*s,lab_,index=np.arange(1,n+1))
        keep=np.zeros(n+1,bool); keep[1:]=mx>thr_hi
        E=keep[lab_]
        yy,xx=np.mgrid[0:H,0:W].astype(float)
        sx=xx+t*nx; sy=yy+t*ny
        chs=chains(E)
        polys=[]
        for ch in chs:
            if len(ch)<6: continue
            a=np.array(ch)
            polys.append(dict(P=np.stack([sx[a[:,0],a[:,1]],sy[a[:,0],a[:,1]]],1),N=np.stack([nx[a[:,0],a[:,1]],ny[a[:,0],a[:,1]]],1),G=(lam*s*s)[a[:,0],a[:,1]]))
        out['%s_s%.1f'%(kind,s)]=polys
        print(kind,s,len(polys))
pickle.dump(out,open('ridges_raw.pkl','wb'))
