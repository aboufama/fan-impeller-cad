import sys; sys.path.insert(0,'/home/user/fan-cad/work/edges02')
from lib import *
SL=np.load('straight_L.npy'); d=np.load('straight_d.npy'); S=np.load('straight_rgb.npy')
n=SL.shape[1]
ref=np.median(SL[(d>=10)&(d<=16)],axis=0)
D=SL-ref[None,:]
piece=490
for i in range(5):
    sl=D[:,i*piece:(i+1)*piece]
    e=np.clip(128+sl*12,0,255).astype(np.uint8)
    e=cv2.cvtColor(cv2.resize(e,None,fx=3,fy=4,interpolation=cv2.INTER_LINEAR),cv2.COLOR_GRAY2BGR)
    s=np.clip(cv2.resize(S[:,i*piece:(i+1)*piece],None,fx=3,fy=4,interpolation=cv2.INTER_LINEAR),0,255).astype(np.uint8)
    for im_ in (e,s):
        for idx in range(i*piece,min(n,(i+1)*piece)):
            if idx%50==0:
                x=(idx-i*piece)*3
                cv2.line(im_,(x,0),(x,8),(0,0,255),1)
                cv2.putText(im_,str(idx),(x+2,10),cv2.FONT_HERSHEY_SIMPLEX,0.35,(0,0,255),1)
        for dd in range(0,18,2):
            y=int((dd+4)/0.25*4)
            cv2.line(im_,(0,y),(8 if dd%10 else 16,y),(0,255,0),1)
    cv2.imwrite(f'z_straight_{i}.png',np.vstack([s,e]))
