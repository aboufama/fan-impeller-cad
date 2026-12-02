# rim-face analysis: profiles of L along inward normal of the fan contour
from lib import *
import json
from scipy import ndimage as ndi
img,lab=load(); L=lab[...,0].astype(np.float64)
Ls=ndi.gaussian_filter(L,0.7)
C=np.array(json.load(open(SCENE+'contour_fan.json'))['points'],float)
n=len(C)
T=np.roll(C,-3,0)-np.roll(C,3,0); T/=np.hypot(T[:,0],T[:,1])[:,None]
Nin=np.stack([-T[:,1],T[:,0]],1)
M=mask_fan()
# check orientation
t=C+3*Nin; ins=M[np.clip(t[:,1].round().astype(int),0,M.shape[0]-1),np.clip(t[:,0].round().astype(int),0,M.shape[1]-1)].mean()
if ins<0.5: Nin=-Nin
print('inside frac',ins)
ds=np.arange(-3,14.01,0.25)
X=C[:,None,0]+ds[None,:]*Nin[:,None,0]; Y=C[:,None,1]+ds[None,:]*Nin[:,None,1]
P=ndi.map_coordinates(Ls,[Y,X],order=3,mode='nearest')
# smooth along contour (5 px)
P=ndi.uniform_filter1d(P,5,axis=0,mode='wrap')
np.savez('rim_profiles.npz',P=P,ds=ds,C=C,Nin=Nin)
# gradient along normal
G=np.gradient(P,ds,axis=1)
# inner boundary of a bright rim: strongest negative gradient for d in [1.5,9]
sel=(ds>=1.5)&(ds<=9)
k=np.argmin(G[:,sel],axis=1); dmin=ds[sel][k]; gmin=G[:,sel][np.arange(n),k]
# plateau: median of L at d 9..13
pl=np.median(P[:,(ds>=9)&(ds<=13)],axis=1)
pk=P[:,(ds>=0.75)&(ds<=6)].max(axis=1)
out=np.stack([np.arange(n),C[:,0],C[:,1],dmin,gmin,pk-pl],1)
np.save('rim_meas.npy',out)
for i in range(0,n,25):
    print('%4d (%6.1f,%6.1f) d_in=%4.2f g=%6.2f rise=%5.2f'%(i,C[i,0],C[i,1],dmin[i],gmin[i],pk[i]-pl[i]))
