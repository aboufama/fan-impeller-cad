"""pass 2: boundaries of the sawn-face band in the straightened (seed-line) frame.
upper = sharp edge on the -offset side (image right / back-face corner); B = end of the bright body on the +offset side;
Cb = end of all neutral (non-bench, non-skin) material on the +offset side (only meaningful where the background is chromatic)."""
import sys; sys.path.insert(0,'/home/user/fan-cad/work/profiles')
from p10_p11_lib import *
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt

def run(name):
    z=np.load(O+f'p{name}_straight1.npz'); c=z['c']; n=z['n']
    q=np.load(O+f'p{name}_straight1_lab.npz'); SL=q['SL']; SC=q['SC']; offs=q['offs']
    ns,no=SL.shape; dn=offs[1]-offs[0]
    # smooth: 1.0 px along station (2 samples), 0.4 px across (1.6 samples)
    Ls=ndi.gaussian_filter(SL,(2.0,1.6)); Cs=ndi.gaussian_filter(SC,(2.0,1.6))
    gL=np.gradient(Ls,dn,axis=1); gC=np.gradient(Cs,dn,axis=1)
    # --- upper edge: L rises / chroma falls with increasing offset; search window offsets [-20,-3]
    score=np.clip(gL,0,None)+1.5*np.clip(-gC,0,None)
    win=(offs>=-20)&(offs<=-3)
    cost=-score.copy(); cost[:,~win]=1e3
    p=dp_path(cost,max_step=1,pen=0.4)
    # sub-pixel: parabola on score around the path
    up=np.empty(ns)
    for i in range(ns):
        j=p[i]; 
        if 0<j<no-1:
            y0,y1,y2=score[i,j-1],score[i,j],score[i,j+1]; d=(y0-2*y1+y2)
            up[i]=offs[j]+(0.5*(y0-y2)/d*dn if d<0 else 0.0)
        else: up[i]=offs[j]
    upscore=score[np.arange(ns),p]
    # --- bright-body end B: walking outward (+offset) from 3 px inside the upper edge, first offset where L < Lthr
    B=np.full(ns,np.nan); Cb=np.full(ns,np.nan); Lband=np.full(ns,np.nan)
    for i in range(ns):
        j0=np.searchsorted(offs,up[i]+3.0)
        j0=min(j0,no-int(6/dn)-2); seg=Ls[i,j0:j0+int(6/dn)]
        lb=np.percentile(seg,80); Lband[i]=lb
        thr=lb-18.0
        k=np.nonzero(Ls[i,j0:]<thr)[0]
        if len(k): 
            j=j0+k[0]; B[i]=offs[j-1]+(Ls[i,j-1]-thr)/(Ls[i,j-1]-Ls[i,j])*dn if j>j0 else offs[j]
        k=np.nonzero(Cs[i,j0:]>14.0)[0]
        if len(k):
            j=j0+k[0]; Cb[i]=offs[j-1]+(14.0-Cs[i,j-1])/(Cs[i,j]-Cs[i,j-1])*dn if j>j0 else offs[j]
    np.savez(O+f'p{name}_edges1.npz',up=up,B=B,Cb=Cb,upscore=upscore,Lband=Lband)
    s=np.arange(ns)*0.5
    fig,ax=plt.subplots(2,1,figsize=(18,9),sharex=True)
    ax[0].plot(s,up,'r',label='upper'); ax[0].plot(s,B,'b',lw=.7,label='B bright end'); ax[0].plot(s,Cb,'g',lw=.7,label='C neutral end')
    ax[0].invert_yaxis(); ax[0].legend(); ax[0].grid(alpha=.3); ax[0].set_ylim(35,-25)
    ax[1].plot(s,B-up,'b',lw=.7,label='B-up'); ax[1].plot(s,Cb-up,'g',lw=.7,label='C-up'); ax[1].plot(s,upscore/5,'r',lw=.5,label='upscore/5'); ax[1].set_ylim(0,40); ax[1].grid(alpha=.3); ax[1].legend()
    ax[1].set_xticks(np.arange(0,510,20))
    plt.tight_layout(); plt.savefig(O+f'p{name}_edges1.png',dpi=60); plt.close()
    # draw on straightened image
    S=np.load(O+f'p{name}_straight1.npz')
    bgr=cv2.imread(P+name+'.png')
    Simg,_=straighten(bgr.astype(np.float32),c,n,half=40,dn=0.25)
    S8=cv2.resize(np.clip(Simg,0,255).astype(np.uint8),None,fx=1,fy=2,interpolation=cv2.INTER_LINEAR)
    T=np.ascontiguousarray(np.transpose(S8,(1,0,2)))
    T=cv2.resize(T,None,fx=1.5,fy=1.5,interpolation=cv2.INTER_LINEAR)   # 6 px per px
    def dr(arr,col):
        ok=np.isfinite(arr)
        pts=np.c_[(np.arange(ns)*0.5*6)[ok],((arr[ok]+40)*6)].astype(np.int32).reshape(-1,1,2)
        cv2.polylines(T,[pts],False,col,1,cv2.LINE_AA)
    dr(up,(0,0,255)); dr(B,(255,0,0)); dr(Cb,(0,160,0))
    for st in range(0,int(ns*0.5),20):
        cv2.putText(T,str(st),(st*6+2,12),cv2.FONT_HERSHEY_SIMPLEX,0.4,(0,0,255),1); cv2.line(T,(st*6,0),(st*6,6),(0,0,255),1)
    w=T.shape[1]//3
    for k in range(3): cv2.imwrite(O+f'p{name}_edges1_{k}.png',T[:,max(0,k*w-30):(k+1)*w+30])
    print(name,'done',T.shape)
for nm in ['10','11']: run(nm)
