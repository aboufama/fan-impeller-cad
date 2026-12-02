import cv2, numpy as np, json
from scipy import ndimage as ndi
from lib import *
from tiles import draw
im,L,C=load()
Ls=cv2.GaussianBlur(L,(0,0),1.0)
seeds={12:((299,957),(433,975)),23:((252,993),(456,1012)),34:((246,1028),(459,1052)),45:((241,1063),(447,1088)),56:((238,1101),(431,1120)),67:((257,1144),(405,1166))}
def dp_path(p0,p1,half=9,pen=1.5,ext=6):
    (u0,v0),(u1,v1)=p0,p1
    us=np.arange(u0-ext,u1+ext+1)
    vc=v0+(us-u0)*(v1-v0)/(u1-u0)
    offs=np.arange(-half,half+1)
    cost=np.array([[Ls[int(round(vc[i]+o)),us[i]] for o in offs] for i in range(len(us))])   # (n_u, n_off)
    # centre prior (weak) to stay near the seed line
    cost=cost+0.15*np.abs(offs)[None,:]
    n,m=cost.shape
    acc=np.full((n,m),1e9); bp=np.zeros((n,m),int); acc[0]=cost[0]
    for i in range(1,n):
        dv=vc[i]-vc[i-1]
        for j in range(m):
            best=1e18;bj=j
            for dj in (-1,0,1):
                k=j+dj
                if 0<=k<m:
                    c=acc[i-1,k]+pen*abs(dj)
                    if c<best: best=c;bj=k
            acc[i,j]=best+cost[i,j]; bp[i,j]=bj
    j=int(np.argmin(acc[-1])); path=[j]
    for i in range(n-1,0,-1):
        j=bp[i,j]; path.append(j)
    path=np.array(path[::-1])
    v=vc+offs[path]
    return np.c_[us,v]
def subpix_band(path,half=5,step=0.25):
    """for each path point: profile across the band along v (bands are ~horizontal: slope<0.2), sub-pixel
    minimum (centre), upper edge (white above -> dark: steepest descent) and lower edge (dark -> white below)."""
    Lf=cv2.GaussianBlur(L,(0,0),0.7)
    out=[]
    for u,v in path:
        s=np.arange(-half-3,half+3+1e-9,step)
        prof=cubic(Lf,np.full(len(s),float(u)),v+s)
        g=np.gradient(prof,step)
        ic=np.argmin(prof[(s>=-2.5)&(s<=2.5)])+np.where(s>=-2.5)[0][0]
        # upper edge: most negative gradient above the minimum ; lower edge: most positive gradient below it
        up=np.where(s<=s[ic])[0]; dn=np.where(s>=s[ic])[0]
        iu=up[np.argmin(g[up])]; idn=dn[np.argmax(g[dn])]
        # band centre as the darkness-weighted centroid between the two edges
        seg=slice(iu,idn+1); w=np.clip(prof[[iu,idn]].max()-prof[seg],0,None)+1e-6
        cen=(s[seg]*w).sum()/w.sum()
        out.append((u,v+cen,v+s[iu],v+s[idn],prof[ic],-g[iu],g[idn]))
    return np.array(out)
if __name__=='__main__':
    bands={}
    for k,(p0,p1) in seeds.items():
        path=dp_path(p0,p1)
        b=subpix_band(path)
        bands[k]=b
        print(k,'n',len(b),'width mean',np.mean(b[:,3]-b[:,2]).round(2),'min L mean',b[:,4].mean().round(1))
    np.save('strip_bands.npy',bands,allow_pickle=True)
    Cst=np.load('cont_strips_ref.npy')
    cen=[b[:,[0,1]] for b in bands.values()]; up=[b[:,[0,2]] for b in bands.values()]; dn=[b[:,[0,3]] for b in bands.values()]
    from tiles import im as _im
    def drawb(box,s,out):
        u0,v0,u1,v1=box
        c=_im[v0:v1,u0:u1].astype(np.float32); c=np.clip((c-30)/(245-30),0,1)*255
        c=cv2.resize(c.astype(np.uint8),None,fx=s,fy=s,interpolation=cv2.INTER_CUBIC)
        for P,col in [(x,(0,0,255)) for x in cen]+[(x,(0,220,0)) for x in up]+[(x,(255,100,0)) for x in dn]:
            Q=((P-[u0,v0]+0.5)*s).astype(np.int32); cv2.polylines(c,[Q.reshape(-1,1,2)],False,col,1,cv2.LINE_AA)
        Q=((Cst-[u0,v0]+0.5)*s).astype(np.int32); cv2.polylines(c,[Q.reshape(-1,1,2)],True,(0,255,255),1,cv2.LINE_AA)
        cv2.imwrite(out,c)
    drawb((225,930,470,1075),6,'t_bands_top.png'); drawb((225,1060,470,1215),6,'t_bands_bot.png')
