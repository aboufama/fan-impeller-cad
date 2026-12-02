import numpy as np
from scipy.optimize import least_squares
import rect
from rect import *
def resid2(par,use2=True,use5=True,detail=False):
    M=M_from_lab(*par); out=[]; info={}
    # px-equivalent: divide residual by local scale ~ R_rect/R_px ; approximate using mean radius in px of raw pts
    if use2:
        for nm in sets2:
            p=E2[nm]; r,R,c=circ_res(hom(M,p)); Rpx=np.hypot(*(p-p.mean(0)).T).mean(); r=r/R*Rpx
            out.append(r/np.sqrt(len(r))*10); info['02_'+nm]=np.sqrt((r**2).mean())
    if use5:
        M5=M@Hi
        for nm in sets5:
            p=E5[nm]; r,R,c=circ_res(hom(M5,p)); Rpx=np.hypot(*(p-p.mean(0)).T).mean(); r=r/R*Rpx
            out.append(r/np.sqrt(len(r))*10); info['05_'+nm]=np.sqrt((r**2).mean())
    return info if detail else np.concatenate(out)
P2=pose02('1.0'); P5=pose05()
MH2=M_from_pinhole(P2['n'],P2['f'],P2['pp']); MH5=M_from_pinhole(P5['n'],P5['f'],P5['pp'])
z=np.load('rect.npz'); MA=z['MA']
def show(nm,par):
    i=resid2(par,detail=True); print(nm,'lab',np.round(par,4),' '.join('%s %.2f'%(k[:9],v) for k,v in i.items()))
show('hub02 ',lab_from_M(MH2)); show('hub05viaH',lab_from_M(MH5@H)); show('A',lab_from_M(MA))
for u2,u5,nm in [(True,False,'only02'),(False,True,'only05'),(True,True,'both')]:
    for start in [lab_from_M(MH2),lab_from_M(MA)]:
        s=least_squares(lambda p:resid2(p,u2,u5),start,x_scale=[0.01]*4)
        show(nm+' fit',s.x)
# 1-D scan in l1 with other three re-fitted
for l1 in [0.0,0.03,0.06,0.09,0.12,0.15,0.2,0.3,0.4,0.5]:
    s=least_squares(lambda p:resid2([l1,p[0],p[1],p[2]]),lab_from_M(MH2)[1:],x_scale=[0.01]*3)
    i=resid2([l1,*s.x],detail=True)
    print('l1 %.2f'%l1,'rest',np.round(s.x,4),'cost %.2f'%s.cost,' '.join('%.2f'%v for v in i.values()))
