import sys
from verify_common import *
# usage: verify_zoom.py name u0 v0 u1 v1 S [contour.json]
name=sys.argv[1]; u0,v0,u1,v1=map(int,sys.argv[2:6]); S=int(sys.argv[6])
src=sys.argv[7] if len(sys.argv)>7 else 'contour_fan.json'
c=np.array(json.load(open(D+src)))
big,tf=crop_up(u0,v0,u1,v1,S)
raw=big.copy()
sel=np.nonzero((c[:,0]>=u0)&(c[:,0]<u1)&(c[:,1]>=v0)&(c[:,1]<v1))[0]
for i in sel:
    q=tf(c[i])[0]; cv2.circle(big,(int(round(q[0]*16)),int(round(q[1]*16))),int(16*max(1,S/8)),(0,0,255),-1,cv2.LINE_AA,shift=4)
    if i%10==0: cv2.putText(big,str(i),(int(q[0])+5,int(q[1])-5),cv2.FONT_HERSHEY_SIMPLEX,0.4,(255,0,255),1,cv2.LINE_AA)
# contrast-stretched raw (gamma to show dark bands)
out=np.hstack([raw,big]) if raw.shape[1]<=800 else np.vstack([raw,big])
cv2.imwrite(D+'verify_tiles/zoom_%s.png'%name,out)
print(out.shape)
