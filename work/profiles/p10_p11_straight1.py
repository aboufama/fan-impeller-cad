"""pass 1: straighten the image along the hand-seeded centre line and save views of it."""
import sys; sys.path.insert(0,'/home/user/fan-cad/work/profiles')
from p10_p11_lib import *
for name in ['10','11']:
    bgr,L,a,b,C=load(name)
    c=smooth_polyline(SEED[name],0.5,ext=(25,45))
    t,n=tangents_normals(c)
    S,offs=straighten(bgr.astype(np.float32),c,n,half=40,dn=0.25)
    # image: rows = station (0.5 px), cols = offset (0.25 px) -> resize so both are 4 px per px
    S8=np.clip(S,0,255).astype(np.uint8)
    S8=cv2.resize(S8,None,fx=1,fy=2,interpolation=cv2.INTER_LINEAR)   # now 4 px/px both ways
    # transpose so station runs left->right
    T=np.ascontiguousarray(np.transpose(S8,(1,0,2)))
    for k in range(0,T.shape[1],80):   # every 20 px of arclength
        cv2.line(T,(k,0),(k,5 if (k//80)%5 else 12),(0,0,255),1)
        if (k//80)%5==0: cv2.putText(T,str(k//4),(k+2,22),cv2.FONT_HERSHEY_SIMPLEX,0.4,(0,0,255),1)
    np.savez(O+f'p{name}_straight1.npz',c=c,n=n,offs=offs)
    h=T.shape[1]//2
    cv2.imwrite(O+f'p{name}_straight1_a.png',T[:,:h+40]); cv2.imwrite(O+f'p{name}_straight1_b.png',T[:,h-40:])
    print(name,len(c),T.shape, 'split at col',h-40)
