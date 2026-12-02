import numpy as np
from fit3d import *
res=np.load('fit3d_results.npy',allow_pickle=True).item()
def azimuth_of(pt,z,Rr,R,t,f):
    """azimuth (deg, fan frame, ccw on screen seen from +Z) of the point of circle (Rr,z) whose projection is nearest to pt; also distance in px"""
    a=np.deg2rad(np.arange(0,360,0.1))
    X=np.c_[Rr*np.cos(a),Rr*np.sin(a),np.full(len(a),z)]
    Q=project(X,R,t,f); d=np.hypot(*(Q-pt).T); k=np.argmin(d)
    return float(np.rad2deg(a[k])),float(d[k])
if __name__=='__main__':
    for key in ((1.0,True),(0.7,True),(1.4,True)):
        p=res[key]; f=key[0]*H_img; R=rot(p[0],p[1]); t=p[2:5]; d=dict(zip(NAMES,p))
        Ro=d['R_out']; H=d['H_wall']; zs=d['z_sil']; Rrim=d['R_rim']
        print('f',f,'R_out',Ro.round(2),'H',H.round(1),'z_sil',zs.round(2),'R_rim',Rrim.round(2))
        for nm,pt,zz,rr in [('b1 low corner @rim',(663,438),-H,Rrim),('b1 wedge apex @sil',(620.5,374.9),zs,Ro),('b1 wedge apex @mid',(620.5,374.9),-H/2,Ro),('b1 ccw junction @sil',(571,340.8),zs,Ro),
                            ('b4 high end @sil',(478,612),zs,Ro),('b4 ccw junction @rim',(479.9,628.2),-H,Rrim),('b4 cw junction @sil',(410.9,590.7),zs,Ro),
                            ('b0 ccw junction @sil',(385.6,387.3),zs,Ro),('b0 cw junction @sil',(497.3,326.5),zs,Ro),('b5 ccw junction @sil',(368.6,536.6),zs,Ro),('b5 cw junction @sil',(359.5,440.8),zs,Ro),
                            ('stub upper-right end @rim',(622,570),-H,Rrim),('stub upper-right end @mid',(622,570),-H*0.6,Ro),('stub lower-left end @rim',(544,632),-H,Rrim),('bump @rim',(652.3,496.7),-H,Rrim),('bump @mid',(652.3,496.7),-H/2,Ro)]:
            az,dd=azimuth_of(np.array(pt,float),zz,rr,R,t,f)
            print(f'   {nm:28s} az={az:7.1f}  dist={dd:5.1f}px')
