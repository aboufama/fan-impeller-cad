import sys
from verify_common import *
from scipy import ndimage as ndi
# usage: verify_zoom2.py name i0 i1 S [contour.json tag]   -> crop around contour idx range, draw contour (red) + my outer-step lin estimate (green) + gamma (cyan)
name=sys.argv[1]; i0,i1,S=map(int,sys.argv[2:5])
src=sys.argv[5] if len(sys.argv)>5 else 'contour_fan.json'; tag=sys.argv[6] if len(sys.argv)>6 else 'orig'
c=np.array(json.load(open(D+src))); N=len(c)
o=np.load(D+'verify_outer_%s.npy'%tag)
cs=ndi.gaussian_filter1d(c,3.0,axis=0,mode='wrap'); t=np.roll(cs,-1,axis=0)-np.roll(cs,1,axis=0); t/=np.linalg.norm(t,axis=1,keepdims=True); n=np.c_[t[:,1],-t[:,0]]
idx=np.arange(i0,i1+1)%N
pad=8
u0,v0=np.floor(c[idx].min(0)-pad).astype(int); u1,v1=np.ceil(c[idx].max(0)+pad).astype(int)
big,tf=crop_up(u0,v0,u1,v1,S); raw=big.copy()
for i in idx:
    q=tf(c[i])[0]; cv2.circle(big,(int(round(q[0]*16)),int(round(q[1]*16))),int(16*max(1,S/8)),(0,0,255),-1,cv2.LINE_AA,shift=4)
    if np.isfinite(o[i,0]):
        q=tf(c[i]+o[i,0]*n[i])[0]; cv2.circle(big,(int(round(q[0]*16)),int(round(q[1]*16))),int(16*max(1,S/8)),(0,255,0),-1,cv2.LINE_AA,shift=4)
    if i%10==0:
        q=tf(c[i])[0]; cv2.putText(big,str(i),(int(q[0])+6,int(q[1])-6),cv2.FONT_HERSHEY_SIMPLEX,0.4,(255,0,255),1,cv2.LINE_AA)
out=np.hstack([raw,big]) if raw.shape[1]<=raw.shape[0]*1.2 else np.vstack([raw,big])
cv2.imwrite(D+'verify_tiles/z2_%s.png'%name,out); print(name,out.shape)
