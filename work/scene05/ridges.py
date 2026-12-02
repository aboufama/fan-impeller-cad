import numpy as np, cv2
from scipy import ndimage as ndi
from skimage.morphology import skeletonize
from skimage.feature import hessian_matrix, hessian_matrix_eigvals
from lib import *
im,L,C=load()
mask=cv2.imread('mask_fan.png',0)>0
loose=ndi.binary_fill_holes(cv2.imread('m_loose_raw.png',0)>0)
def ridge_lines(region,sigma=2.5,thr_q=0.93,min_len=25,bright=True):
    Ls=L.astype(np.float64)
    Hm=hessian_matrix(Ls,sigma=sigma,order='rc',use_gaussian_derivatives=True)
    ev=hessian_matrix_eigvals(Hm)       # ev[0]>=ev[1]
    strength=-ev[1] if bright else ev[0]   # bright ridge: strongly negative second derivative across
    inner=ndi.binary_erosion(region,iterations=int(3*sigma))
    s=np.where(inner,strength,0)
    thr=np.quantile(s[inner],thr_q)
    sk=skeletonize(s>max(thr,0.25))
    lab,n=ndi.label(sk,structure=np.ones((3,3)))
    out=[]
    for i in range(1,n+1):
        ys,xs=np.where(lab==i)
        if len(ys)<min_len: continue
        # order points along the principal direction
        P=np.c_[xs,ys].astype(float); c=P.mean(0); w,V=np.linalg.eigh(np.cov((P-c).T)); k=np.argsort((P-c)@V[:,1])
        P=P[k]
        # smooth
        P=np.c_[ndi.gaussian_filter1d(P[:,0],2),ndi.gaussian_filter1d(P[:,1],2)]
        out.append((float(s[ys,xs].mean()),P))
    out.sort(key=lambda x:-x[0]*len(x[1]))
    return out
if __name__=='__main__':
    hub=np.zeros(L.shape,np.uint8); cv2.ellipse(hub,((502.5,471.1),(2*152,2*146),-32.7),1,-1)
    blades=mask&(hub==0)
    lab,n=ndi.label(blades)
    res={}
    vis=im.copy()
    for i in range(1,n+1):
        reg=lab==i
        if reg.sum()<3000: continue
        cy,cx=ndi.center_of_mass(reg)
        rl=ridge_lines(reg)
        print('region centroid',round(cx),round(cy),'area',reg.sum(),'ridges',[(round(s,2),len(P)) for s,P in rl[:4]])
        res[(round(cx),round(cy))]=[P for s,P in rl[:3]]
        for j,(s,P) in enumerate(rl[:3]):
            cv2.polylines(vis,[P.astype(np.int32).reshape(-1,1,2)],False,[(0,0,255),(0,160,0),(255,0,0)][j],1,cv2.LINE_AA)
    rl=ridge_lines(loose)
    print('loose ridges',[(round(s,2),len(P)) for s,P in rl[:4]])
    res['loose']=[P for s,P in rl[:3]]
    for j,(s,P) in enumerate(rl[:3]):
        cv2.polylines(vis,[P.astype(np.int32).reshape(-1,1,2)],False,[(0,0,255),(0,160,0),(255,0,0)][j],1,cv2.LINE_AA)
    np.save('ridges_tmp.npy',res,allow_pickle=True)
    cv2.imwrite('dbg_ridges.png',vis)
    big=cv2.resize(vis[130:830,120:840],None,fx=1.6,fy=1.6,interpolation=cv2.INTER_CUBIC); cv2.imwrite('dbg_ridges_fan.png',big)
    big=cv2.resize(vis[925:1215,460:710],None,fx=3,fy=3,interpolation=cv2.INTER_CUBIC); cv2.imwrite('dbg_ridges_loose.png',big)
