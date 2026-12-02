"""8x zoom of the straightened band (seed line) for judging what is solid face and what is inked burr."""
import sys; sys.path.insert(0,'/home/user/fan-cad/work/profiles')
from p10_p11_lib import *
for name,ranges in [('10',[(20,150),(140,270),(260,390),(370,500)]),('11',[(15,145),(135,265),(255,385),(370,500)])]:
    bgr,L,a,b,C=load(name)
    z=np.load(O+f'p{name}_straight1.npz'); c=z['c']; n=z['n']
    for k,(s0,s1) in enumerate(ranges):
        cc=c[int(s0*2):int(s1*2)+1]; nn=n[int(s0*2):int(s1*2)+1]
        cc8=resample(cc,0.125)
        # normals for the fine resampling
        t,n8=tangents_normals(cc8,sm=24)
        S,offs=straighten(bgr.astype(np.float32),cc8,n8,half=30,dn=0.125,order=3)
        T=np.ascontiguousarray(np.transpose(np.clip(S,0,255).astype(np.uint8),(1,0,2)))
        for st in range(int(np.ceil(s0/10)*10),s1,10):
            X=int((st-s0)*8); cv2.line(T,(X,0),(X,8),(0,0,255),1); cv2.putText(T,str(st),(X+2,20),cv2.FONT_HERSHEY_SIMPLEX,0.4,(0,0,255),1)
        for o in range(-30,31,5):
            Y=int((o+30)*8); cv2.line(T,(0,Y),(8,Y),(0,0,255),1); cv2.putText(T,str(o),(10,Y+4),cv2.FONT_HERSHEY_SIMPLEX,0.35,(0,0,255),1)
        cv2.imwrite(O+f'p{name}_zs_{k}.png',T); print(name,k,T.shape)
