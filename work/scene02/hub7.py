import cv2, numpy as np
from scipy import ndimage as ndi
from skimage import measure
from lib import *
from hub3 import ring_con, fit_con, TH, RHO
from hub1 import ring_points, L, fit_ring
from hub2 import view
im=load()
# bore dark region
Ls=cv2.GaussianBlur(L,(0,0),0.6)
sub=Ls[330:372,372:416]
print('bore min L',sub.min(),'surround',np.percentile(sub,90))
lvl=(sub.min()+np.percentile(sub,90))/2
cs=measure.find_contours(sub,lvl)
cb=max(cs,key=len)[:,::-1]+[372,330]
print('bore contour n',len(cb),'bbox',cb.min(0).round(1),cb.max(0).round(1),'level',lvl)
e_b,rms_b=fit_ellipse(cb); print('bore free ellipse',{k:round(v,2) for k,v in e_b.items()},'rms',round(rms_b,2))
# split: points on lower flat = large residual to an ellipse fitted to the upper arc
# upper arc: points with v < centroid v
cen=cb.mean(0)
# rotate into ellipse frame (theta TH): coordinates along major (x') and minor (y') axis
th=np.deg2rad(TH); Rm=np.array([[np.cos(th),np.sin(th)],[-np.sin(th),np.cos(th)]])
q=(cb-cen)@Rm.T
upper=cb[q[:,1]<0.5]
e_up,p_up=fit_con(upper,dict(cx=cen[0],cy=cen[1],a=10.5))
print('bore upper arc constrained',{k:round(float(v),2) for k,v in e_up.items()})
d=ell_dist(cb,e_up)
flat=cb[(d<-1.0)&(q[:,1]>0)]
print('flat pts',len(flat))
if len(flat)>5:
    m=flat.mean(0); u,s,vt=np.linalg.svd(flat-m); dv=vt[0]; r=(flat-m)@vt[1]
    tt=(flat-m)@dv
    print('flat line through',m.round(2),'dir',dv.round(3),'angle',np.rad2deg(np.arctan2(dv[1],dv[0])).round(1),'rms',np.sqrt((r**2).mean()).round(2),'ends',(m+dv*tt.min()).round(1),(m+dv*tt.max()).round(1))
    # flat offset from ellipse centre along minor axis in units of b
    qc=(m-np.array([e_up['cx'],e_up['cy']]))@Rm.T
    print('flat offset from bore centre along minor axis: %.2f px = %.2f of b'%(qc[1],qc[1]/e_up['b']))
np.save('tmp_bore.npy',dict(contour=cb,e_free=e_b,e_up=e_up,p_up=p_up,flat=flat),allow_pickle=True)
# countersink / ring around bore
try:
    ck,pck=ring_con(dict(cx=e_up['cx'],cy=e_up['cy'],a=14.0),sigma=0.8,win=2.0,minstr=0.25,name='bore_outer_ring')
except Exception as ex: print('ring fail',ex); ck=None;pck=None
np.save('tmp_bore_ring.npy',dict(e=ck,p=pck),allow_pickle=True)
cv=up(im,372,330,416,372,20)
draw_poly(cv,cb,372,330,20,(0,255,255),True,1)
draw_ellipse(cv,e_up,372,330,20,(0,0,255),1)
if ck is not None: 
    draw_ellipse(cv,ck,372,330,20,(0,255,0),1); draw_pts(cv,pck,372,330,20,(0,255,0),2)
if len(flat)>5: draw_pts(cv,flat,372,330,20,(255,0,255),2)
cv2.imwrite('z_bore_fit.png',cv)
# dimples
Lb=cv2.GaussianBlur(L,(0,0),1.0); Lbg=cv2.GaussianBlur(L,(0,0),5.0)
dd=Lb-Lbg
for nm,(x,y) in (('d1',(369,302)),('d2',(463.6,361.6)),('d3',(352.4,411))):
    xi,yi=int(round(x)),int(round(y)); w=7
    sub=dd[yi-w:yi+w+1,xi-w:xi+w+1]
    k=np.unravel_index(np.argmin(sub),sub.shape)
    # centroid of darkness
    wgt=np.clip(-(sub-np.percentile(sub,30)),0,None); ys,xs=np.mgrid[-w:w+1,-w:w+1]
    cx=xi+(wgt*xs).sum()/wgt.sum(); cy=yi+(wgt*ys).sum()/wgt.sum()
    print(nm,'darkest',xi-w+k[1],yi-w+k[0],'val',sub.min().round(1),'centroid',round(cx,1),round(cy,1))
