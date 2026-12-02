"""Straighten the band along the seed curve and save L*/chroma maps for inspection."""
import sys, numpy as np, cv2
from p07_p08_lib import *
for name in ['07','08']:
    im,L,C,a,b=load(name)
    c,s=seed_curve(name,0.5,ext=(25,25))
    t,n=tangents_normals(c)
    Ls,offs=straighten(L,c,n,40,0.25); Cs,_=straighten(C,c,n,40,0.25)
    rgb=np.dstack([straighten(im[...,k].astype(np.float32),c,n,40,0.25,order=1)[0] for k in range(3)])
    np.savez(O+f'p{name}_straight0.npz',c=c,s=s,n=n,t=t,Ls=Ls,Cs=Cs,offs=offs)
    # image: rows = offset, columns = arclength. 2 px per 0.5px along, 4 samples per px across -> show at 4x both ways
    def viz(A,lo,hi):
        A=np.clip((A.T-lo)/(hi-lo),0,1)*255
        A=cv2.resize(A.astype(np.uint8),None,fx=2*1.0,fy=1.0,interpolation=cv2.INTER_LINEAR)  # 4x along, 4x across
        return A
    V=np.clip(rgb.transpose(1,0,2),0,255).astype(np.uint8); V=cv2.resize(V,None,fx=2,fy=1,interpolation=cv2.INTER_LINEAR)
    for k in range(0,len(s),100):
        cv2.line(V,(k*2,0),(k*2,8),(0,0,255),1); cv2.putText(V,'%d'%s[k],(k*2+2,12),cv2.FONT_HERSHEY_SIMPLEX,0.4,(0,0,255),1)
    for o in range(-40,41,10):
        r=int((o+40)/0.25); cv2.line(V,(0,r),(10,r),(0,0,255),1); cv2.putText(V,str(o),(12,r+4),cv2.FONT_HERSHEY_SIMPLEX,0.35,(0,0,255),1)
    W=V.shape[1]; h=W//2
    cv2.imwrite(O+f'p{name}_straight0_a.png',V[:,:h+20]); cv2.imwrite(O+f'p{name}_straight0_b.png',V[:,h-20:])
    print(name,len(s),V.shape)
