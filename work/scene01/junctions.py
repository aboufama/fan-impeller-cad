import numpy as np, cv2
from scipy import ndimage as ndi
c=np.load('contour_final_tmp.npy'); N=len(c)
k=5
t1=c-np.roll(c,k,axis=0); t2=np.roll(c,-k,axis=0)-c
ang=np.degrees(np.arctan2(t1[:,0]*t2[:,1]-t1[:,1]*t2[:,0],(t1*t2).sum(1)))  # turning angle; clockwise contour in image coords (v down) -> convex = positive
angs=ndi.gaussian_filter1d(ang,1.0,mode='wrap')
# concave corners: negative turning
idx=[i for i in range(N) if angs[i]<-18 and angs[i]==angs[np.arange(i-8,i+9)%N].min()]
for i in idx: print(i,c[i].round(1),round(angs[i],1))
ctr=np.array([481.0,590.0])
r=np.hypot(*(c-ctr).T)
# tips: local maxima of r
rs=ndi.gaussian_filter1d(r,3,mode='wrap')
tips=[i for i in range(N) if rs[i]==rs[np.arange(i-150,i+151)%N].max()]
for i in tips: print('tip',i,c[i].round(1),r[i].round(1), 'angle',np.degrees(np.arctan2(c[i,1]-ctr[1],c[i,0]-ctr[0])).round(1))
