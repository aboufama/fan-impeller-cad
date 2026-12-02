import numpy as np, cv2
from lib import *
d=np.load('h0205.npz'); H=d['H']
def decomp(f2,f5,pp2,pp5):
    K2=np.array([[f2,0,pp2[0]],[0,f2,pp2[1]],[0,0,1]]); K5=np.array([[f5,0,pp5[0]],[0,f5,pp5[1]],[0,0,1]])
    Hn=np.linalg.inv(K5)@H@K2
    S=np.linalg.svd(Hn,compute_uv=False); Hn/=S[1]
    nsol,Rs,ts,ns=cv2.decomposeHomographyMat(Hn,np.eye(3))
    sols=[(R,t.ravel(),n.ravel()) for R,t,n in zip(Rs,ts,ns) if n.ravel()[2]<0]
    sols.sort(key=lambda s:s[2][2]); return sols[0]
hub2=np.array([395.,355.]); hub5=np.array([499.5,468.5])
nh2=pose02('1.0')['n']; nh5=pose05()['n']
for d2 in [(0,0),(80,0),(-80,0),(0,80),(0,-80)]:
    for d5 in [(0,0),(100,0),(-100,0),(0,100),(0,-100)]:
        pp2=(399.5+d2[0],561.5+d2[1]); pp5=(476.5+d5[0],679.5+d5[1])
        R,t,n=decomp(1124,1360,pp2,pp5); n5=R@n
        # nadir pixel positions (bench normal vanishing point) in each image
        v2=(pp2[0]+1124*n[0]/n[2], pp2[1]+1124*n[1]/n[2]); v5=(pp5[0]+1360*n5[0]/n5[2], pp5[1]+1360*n5[1]/n5[2])
        print(d2,d5,'n02',np.round(n,3),'n05',np.round(n5,3),'nadir02 (%.0f,%.0f) nadir05 (%.0f,%.0f)'%(v2+v5))
print('hub-normal nadirs: 02', 399.5+1124*nh2[0]/nh2[2], 561.5+1124*nh2[1]/nh2[2], ' 05', 476.5+1360*nh5[0]/nh5[2], 679.5+1360*nh5[1]/nh5[2])
