"""Pass 1: per-column boundary candidates in the straightened (s, offset) domain of the seed curve; chunked 6x overlays."""
import sys, numpy as np, cv2
from p07_p08_lib import *
def run(name):
    im,L,C,a,b=load(name)
    c,s=seed_curve(name,0.5,ext=(25,25)); t,n=tangents_normals(c)
    half=40; dn=0.25
    Ls,offs=straighten(L,c,n,half,dn); Cs,_=straighten(C,c,n,half,dn)
    Ls=gaussian_filter(Ls,(2.0,1.0)); Cs=gaussian_filter(Cs,(2.0,1.0))   # sigma 1 px along s, 0.25 px across
    W=Ls-Cs                                   # whiteness: sawn face ~85, shadowed lower face ~18, tan bench ~5, skin <0
    i0=np.argmin(np.abs(offs))
    N=len(s); up_w=np.full(N,np.nan); lo_w=np.full(N,np.nan); up_g=np.full(N,np.nan); core=np.full(N,np.nan)
    for i in range(N):
        w=W[i]
        # core = centre of the brightest-white 8 px window within +-12 px of the seed
        k=np.ones(int(8/dn))/int(8/dn); ws=np.convolve(w,k,'same')
        lo=int((half-12)/dn); hi=int((half+12)/dn); j=lo+np.argmax(ws[lo:hi]); core[i]=offs[j]
        wc=ws[j]
        if wc<60: continue
        thr=45.0
        # scan up from the core: first crossing below thr
        jj=j
        while jj>0 and w[jj]>thr: jj-=1
        if jj>0: up_w[i]=offs[jj]+(thr-w[jj])/(w[jj+1]-w[jj])*dn
        jj=j
        while jj<len(w)-1 and w[jj]>thr: jj+=1
        if jj<len(w)-1: lo_w[i]=offs[jj]-(thr-w[jj])/(w[jj-1]-w[jj])*dn
    np.savez(O+f'p{name}_det1.npz',c=c,s=s,n=n,t=t,offs=offs,up_w=up_w,lo_w=lo_w,core=core)
    return c,s,n,offs,up_w,lo_w,core

def overlay_chunks(name, c, n, s, curves, tag, half=30, z=6, chunk=170, cols=None):
    """curves: list of (offset_array(s), bgr). Draw on straightened RGB chunks at zoom z."""
    im=cv2.imread(P+name+'.png')
    offs=np.arange(-half,half+1e-9,1.0/z)
    # resample curve at 1/z px step along s
    sf=np.arange(s[0],s[-1],1.0/z)
    cu=np.c_[np.interp(sf,s,c[:,0]),np.interp(sf,s,c[:,1])]; nu=np.c_[np.interp(sf,s,n[:,0]),np.interp(sf,s,n[:,1])]
    X=cu[:,0][:,None]+offs[None,:]*nu[:,0][:,None]; Y=cu[:,1][:,None]+offs[None,:]*nu[:,1][:,None]
    rgb=np.dstack([map_coordinates(im[...,k].astype(np.float32),[Y,X],order=3,mode='nearest') for k in range(3)])
    V=np.clip(rgb.transpose(1,0,2),0,255).astype(np.uint8).copy()
    for arr,col in curves:
        a=np.interp(sf,s,np.where(np.isfinite(arr),arr,0)); ok=np.interp(sf,s,np.isfinite(arr).astype(float))>0.99
        for k in range(len(sf)):
            if ok[k]:
                r=int(round((a[k]+half)*z))
                if 0<=r<V.shape[0]: V[r,k]=col
    for sv in np.arange(np.ceil(s[0]/10)*10,s[-1],10):
        k=int((sv-s[0])*z); cv2.line(V,(k,0),(k,6 if sv%50 else 14),(0,0,255),1)
        if sv%50==0: cv2.putText(V,'%d'%sv,(k+2,24),cv2.FONT_HERSHEY_SIMPLEX,0.4,(0,0,255),1)
    for o in range(-half,half+1,5):
        r=int((o+half)*z)
        for k0 in range(0,V.shape[1],chunk*z-120):
            cv2.line(V,(k0,r),(k0+8,r),(0,0,255),1); cv2.putText(V,str(o),(k0+10,r+4),cv2.FONT_HERSHEY_SIMPLEX,0.33,(0,0,255),1)
    out=[]
    k=0; idx=0
    while k<V.shape[1]:
        fn=O+f'p{name}_{tag}_{idx}.png'; cv2.imwrite(fn,V[:,k:k+chunk*z]); out.append(fn); k+=chunk*z-120; idx+=1
    return out
if __name__=='__main__':
    for name in sys.argv[1:]:
        c,s,n,offs,up_w,lo_w,core=run(name)
        print(name, 'N',len(s), 'up_w finite',np.isfinite(up_w).sum(),'lo_w',np.isfinite(lo_w).sum())
        print(overlay_chunks(name,c,n,s,[(up_w,(0,255,0)),(lo_w,(255,0,255)),(core,(0,200,255))],'det1'))
