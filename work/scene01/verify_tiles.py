import sys
from verify_common import *
src=sys.argv[1] if len(sys.argv)>1 else 'contour_fan.json'
tag=sys.argv[2] if len(sys.argv)>2 else 'orig'
c=np.array(json.load(open(D+src)))
ign=cv2.imread(D+'mask_ignore.png',0)
S=5; T=176; step=168
u_min,v_min=np.floor(c.min(0)).astype(int)-8; u_max,v_max=np.ceil(c.max(0)).astype(int)+8
k=0
for v0 in range(v_min,v_max,step):
    for u0 in range(u_min,u_max,step):
        sel=(c[:,0]>=u0)&(c[:,0]<u0+T)&(c[:,1]>=v0)&(c[:,1]<v0+T)
        if sel.sum()<5: continue
        big,tf=crop_up(u0,v0,u0+T,v0+T,S)
        # ignore mask tint
        ig=cv2.resize(ign[v0:v0+T,u0:u0+T],None,fx=S,fy=S,interpolation=cv2.INTER_NEAREST)
        big[ig>0]=(0.6*big[ig>0]+0.4*np.array([255,255,0])).astype(np.uint8)
        # contour as dots every vertex (1px spacing) so the underlying edge shows in between
        idx=np.nonzero(sel)[0]
        for i in idx:
            q=tf(c[i])[0]
            cv2.circle(big,(int(round(q[0]*16)),int(round(q[1]*16))),12,(0,0,255),-1,cv2.LINE_AA,shift=4)
        for i in idx[idx%50==0]:
            q=tf(c[i])[0]; cv2.putText(big,str(i),(int(q[0])+4,int(q[1])-4),cv2.FONT_HERSHEY_SIMPLEX,0.45,(255,0,255),1,cv2.LINE_AA)
        cv2.putText(big,'u0=%d v0=%d'%(u0,v0),(5,15),cv2.FONT_HERSHEY_SIMPLEX,0.5,(0,255,0),1,cv2.LINE_AA)
        cv2.imwrite(D+'verify_tiles/%s_%02d_u%d_v%d.png'%(tag,k,u0,v0),big); k+=1
print(k,'tiles')
