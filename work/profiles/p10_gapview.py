"""photo 10: enhanced 8x view of the stretch where the upper edge lies against a blurred white bench strip."""
import sys; sys.path.insert(0,'/home/user/fan-cad/work/profiles')
from p10_p11_lib import *
name='10'
bgr,L,a,b,C=load(name)
z=np.load(O+f'p{name}_trace.npz'); c=z['seed_c']; n=z['seed_n']; s=z['s']; up_s=z['up_s']; up=z['up']
s0,s1=140,300
i0,i1=int(s0*2),int(s1*2)
cc=resample(c[i0:i1+1],0.125); t,nn=tangents_normals(cc,sm=24)
SL,offs=straighten(L,cc,nn,half=22,dn=0.125,order=3)
# local contrast: subtract a strong blur ACROSS the band only weakly; simple gamma stretch of the top range
E=np.clip((SL-70)/(100-70),0,1)**2.2
E8=(255*E).astype(np.uint8)
cl=cv2.createCLAHE(clipLimit=4.0,tileGridSize=(4,8)); E8=cl.apply(E8)
T=cv2.cvtColor(np.ascontiguousarray(E8.T),cv2.COLOR_GRAY2BGR)
T2=T.copy()
sx=(s[i0:i1+1]-s0)*8
for arr,col in [(up_s,(0,0,255)),(up,(0,200,255))]:
    y=(arr[i0:i1+1]+22)*8
    cv2.polylines(T2,[np.c_[sx,y].astype(np.int32).reshape(-1,1,2)],False,col,1,cv2.LINE_AA)
for im in (T,T2):
    for st in range(s0,s1,10):
        X=(st-s0)*8; cv2.line(im,(X,0),(X,8),(0,0,255),1); cv2.putText(im,str(st),(X+2,20),cv2.FONT_HERSHEY_SIMPLEX,0.4,(0,0,255),1)
    for o in range(-20,21,2):
        Y=(o+22)*8; cv2.line(im,(0,Y),(6 if o%10 else 14,Y),(0,0,255),1)
        if o%4==0: cv2.putText(im,str(o),(16,Y+4),cv2.FONT_HERSHEY_SIMPLEX,0.35,(0,0,255),1)
cv2.imwrite(O+'p10_gap_a.png',T[:, :650]); cv2.imwrite(O+'p10_gap_b.png',T[:,630:]); cv2.imwrite(O+'p10_gap_fit_a.png',T2[:, :650]); cv2.imwrite(O+'p10_gap_fit_b.png',T2[:,630:])
print([ (int(st), round(float(up_s[int(st*2)]),1)) for st in range(140,301,10)])
