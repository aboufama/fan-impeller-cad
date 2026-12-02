import cv2, numpy as np, json
from scipy import ndimage as ndi, optimize as opt
im=cv2.imread('/home/user/fan-cad/photos/01.png')
lab=cv2.cvtColor(im,cv2.COLOR_BGR2LAB).astype(np.float32); L=lab[...,0]; b=lab[...,2]-128
E=np.load('ruler_edges.npy',allow_pickle=True).item()
obs=np.load('ruler_obs.npy',allow_pickle=True)
X=np.array([[o[0],o[1]] for o in obs],float); UV=np.array([[o[2],o[3]] for o in obs],float); fam=np.array([o[4] for o in obs])
top=E['top'][E['st']]; bot=E['bot'][E['sb']]
def Hmat(h): return np.append(h,1.0).reshape(3,3)
def apply(H,P):
    q=np.c_[P,np.ones(len(P))]@H.T; return q[:,:2]/q[:,2:3]
def applyinv(H,P): return apply(np.linalg.inv(H),P)
# initial DLT from tick obs
def dlt(X,UV):
    A=[]
    for (x,y),(u,v) in zip(X,UV):
        A.append([x,y,1,0,0,0,-u*x,-u*y,-u]); A.append([0,0,0,x,y,1,-v*x,-v*y,-v])
    _,_,vt=np.linalg.svd(np.array(A)); H=vt[-1].reshape(3,3); return H/H[2,2]
H0=dlt(X,UV)
def resid(h):
    H=Hmat(h)
    r1=(apply(H,X)-UV); r1=np.c_[r1[:,0],0.3*r1[:,1]].ravel()
    # edge points: back-project to rule coords, f should be 0 / 1 -> convert to px via local scale (~72 px per unit f)
    ft=applyinv(H,top)[:,1]*72.0; fb=(applyinv(H,bot)[:,1]-1.0)*72.0
    return np.concatenate([r1,0.25*ft,0.25*fb])   # edges are many (each column) and correlated -> downweight
r=opt.least_squares(resid,H0.ravel()[:8],loss='soft_l1',f_scale=0.6)
H=Hmat(r.x)
ru=(apply(H,X)-UV)[:,0]
print('homography (x_in, frac_across) -> (u,v):\n',H)
for f_ in np.unique(fam): print(f_, 'n',(fam==f_).sum(),'u-rms',np.sqrt((ru[fam==f_]**2).mean()).round(3),'mean',ru[fam==f_].mean().round(3))
print('overall tick u rms',np.sqrt((ru**2).mean()).round(3))
print('edge rms px: top',(applyinv(H,top)[:,1]*72).std().round(3),'bot',((applyinv(H,bot)[:,1]-1)*72).std().round(3))
np.save('ruler_H.npy',H)
# ---- rule ends: detect right end edge (rule->bench) along rows
bs=cv2.GaussianBlur(b,(0,0),0.8)
def end_edge(vs,ulo,uhi,sign):
    out=[]
    for v in vs:
        rowp=bs[v,ulo:uhi]; g=np.gradient(rowp)*sign; j=int(np.argmax(g))
        if 0<j<len(g)-1 and g[j]>3:
            y0,y1,y2=g[j-1],g[j],g[j+1]; den=y0-2*y1+y2
            out.append((ulo+j+(0.5*(y0-y2)/den if den<0 else 0),v))
    return np.array(out)
right=end_edge(range(1024,1084),775,805,+1)   # b increases leaving the rule to the right
xr=applyinv(H,right)
print('right end: n',len(right),'x_in mean %.4f std %.4f'%(xr[:,0].mean(),xr[:,0].std()),' u range',right[:,0].min().round(2),right[:,0].max().round(2))
left=end_edge(range(1022,1040),222,245,-1)   # only the upper part not covered by the thumb
if len(left):
    xl=applyinv(H,left)
    print('left end (upper part, near thumb): n',len(left),'x_in mean %.4f std %.4f'%(xl[:,0].mean(),xl[:,0].std()), left[:3])
else: print('left end: no edge points found')
np.save('ruler_ends.npy',dict(right=right,left=left),allow_pickle=True)
# inch marks at edges
for k in range(0,7):
    t=apply(H,np.array([[k,0.0]]))[0]; bt=apply(H,np.array([[k,1.0]]))[0]
    print(k,'top',t.round(2),'bottom',bt.round(2),'width px',np.hypot(*(bt-t)).round(2))
