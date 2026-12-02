# synthetic check of the edge estimators: disk of known radius, blur in linear light, sRGB encode
from verify_edge import *
import verify_edge as ve
from scipy.ndimage import gaussian_filter
def lin2srgb(x): return np.where(x<=0.0031308, 12.92*x, 1.055*np.power(np.clip(x,0,None),1/2.4)-0.055)
H=W=400; S=8
yy,xx=np.mgrid[0:H*S,0:W*S]; xx=(xx+0.5)/S-0.5; yy=(yy+0.5)/S-0.5
R=120.3; cx,cy=200.2,199.7
inside=((xx-cx)**2+(yy-cy)**2<R*R).astype(float)
for sig in (0.7,1.0,1.5):
    out=[]
    for c,(fg,bg) in enumerate(((0.72,0.10),(0.78,0.22),(0.80,0.33))):  # BGR linear: white plastic vs brown bench
        hi=fg*inside+bg*(1-inside)
        hi=gaussian_filter(hi,sig*S)
        lo=hi.reshape(H,S,W,S).mean((1,3))
        out.append(lo)
    lin=np.stack(out,-1)
    srgb=np.round(lin2srgb(lin)*255).astype(np.uint8)
    ve._LIN=ve.srgb2lin(srgb)
    th=np.linspace(0,2*np.pi,720,endpoint=False)
    B=np.c_[cx+R*np.cos(th),cy+R*np.sin(th)]; N=np.c_[np.cos(th),np.sin(th)]
    t_half,t_grad,con,_,_=edge_along_normals(B,N)
    # author's-style: gradient max of smoothed L (sigma 0.8)
    L=cv2.cvtColor(srgb,cv2.COLOR_BGR2LAB)[:,:,0].astype(np.float64)
    L=gaussian_filter(L,0.8)
    t=np.arange(-7,7.01,0.25)
    X=B[:,0,None]+t[None]*N[:,0,None]; Y=B[:,1,None]+t[None]*N[:,1,None]
    pr=map_coordinates(L,[Y,X],order=3)
    g=-np.gradient(pr,axis=1); j=np.argmax(g,axis=1); tl=[]
    for i,k in enumerate(j):
        y0,y1,y2=g[i,k-1],g[i,k],g[i,k+1]; tl.append(t[k]+0.25*0.5*(y0-y2)/(y0-2*y1+y2))
    print('blur sigma %.1f: half-level bias %+.3f (sd %.3f) | lin-lum gradmax %+.3f (sd %.3f) | L(sigma0.8) gradmax %+.3f'%(sig,np.nanmean(t_half),np.nanstd(t_half),np.nanmean(t_grad),np.nanstd(t_grad),np.mean(tl)))
