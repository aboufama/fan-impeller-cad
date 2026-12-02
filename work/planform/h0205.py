# bench-texture homography between photos 02 and 05, and plane-normal check
import numpy as np, cv2, json
from lib import *
I2=img('02'); I5=img('05')
def bench_mask(I):
    lab=cv2.cvtColor(I,cv2.COLOR_BGR2LAB)
    L=lab[...,0].astype(float)*100/255; a=lab[...,1].astype(float)-128; b=lab[...,2].astype(float)-128
    white=((L>62)&(np.hypot(a,b)<14)).astype(np.uint8)
    white=cv2.dilate(white,np.ones((31,31),np.uint8))
    return ((1-white)*255).astype(np.uint8)
m2=bench_mask(I2); m5=bench_mask(I5)
# also mask the hub shadow region roughly? shadows move little (same light) - keep, RANSAC handles
cv2.imwrite('dbg_benchmask02.png',m2); cv2.imwrite('dbg_benchmask05.png',m5)
sift=cv2.SIFT_create(nfeatures=20000, contrastThreshold=0.01)
g2=cv2.cvtColor(I2,cv2.COLOR_BGR2GRAY); g5=cv2.cvtColor(I5,cv2.COLOR_BGR2GRAY)
k2,d2=sift.detectAndCompute(g2,m2); k5,d5=sift.detectAndCompute(g5,m5)
print(len(k2),len(k5))
bf=cv2.BFMatcher(cv2.NORM_L2)
mm=bf.knnMatch(d2,d5,k=2)
good=[m for m,n in mm if m.distance<0.75*n.distance]
p2=np.float32([k2[m.queryIdx].pt for m in good]); p5=np.float32([k5[m.trainIdx].pt for m in good])
print('good',len(good))
H,inl=cv2.findHomography(p2,p5,cv2.RANSAC,1.5,maxIters=20000,confidence=0.9999)
inl=inl.ravel().astype(bool); print('inliers',inl.sum())
# refine LSQ on inliers
H,_=cv2.findHomography(p2[inl],p5[inl],0)
pr=cv2.perspectiveTransform(p2[inl][None],H)[0]
res=np.linalg.norm(pr-p5[inl],axis=1); print('rms px',np.sqrt((res**2).mean()),'median',np.median(res))
np.savez('h0205.npz',H=H,p2=p2[inl],p5=p5[inl])
# spatial coverage
print('p2 range',p2[inl].min(0),p2[inl].max(0)); 
hist,_,_=np.histogram2d(p2[inl][:,1],p2[inl][:,0],bins=[6,4],range=[[0,1124],[0,800]]); print(hist.astype(int))
