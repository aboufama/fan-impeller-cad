import numpy as np, cv2
from hub2 import *
from fit3d import *
import fit3d
from tiles import draw
res=np.load('fit3d_results.npy',allow_pickle=True).item()
f_=np.load('hub_feats_tmp.npy',allow_pickle=True)
g=lambda n:[x for x in f_ if x['name']==n][0]
E=lambda x:np.array([x['cx'],x['cy'],x['a'],x['b'],np.deg2rad(x['theta_deg'])])
e_sil=E(g('wall_silhouette_far'))
G2=cv2.GaussianBlur(L,(0,0),0.8)
# blade-4 root line: crease minimum between wall and blade upper surface, along normals of the silhouette ellipse
root4=[]
for tt in np.arange(131,159,1.0):
    P0=ell_pts(e_sil,np.deg2rad([tt]))[0]; N=ell_normal(e_sil,np.deg2rad([tt]))[0]
    s=np.arange(-4,12,0.25); prof=cubic(G2,P0[0]+N[0]*s,P0[1]+N[1]*s)
    gk=np.gradient(prof,0.25); k=np.argmax(gk)      # steepest brightening going outward (crease -> blade surface)
    kmin=np.argmin(prof[:k+1]) if k>0 else 0
    root4.append(P0+N*s[kmin])
root4=np.array(root4)
np.save('root4_pts.npy',root4)
key=(1.0,True); p=res[key]; f=key[0]*H_img; R=rot(p[0],p[1]); t=p[2:5]; d=dict(zip(NAMES,p))
Ro=d['R_out']
def cyl_coords(pt):
    """(azimuth deg, z) of the point on the cylinder R_out seen at image point pt (nearer intersection)"""
    dr=np.array([(pt[0]-PP[0])/f,(pt[1]-PP[1])/f,1.0])
    a=R.T@dr; b=-R.T@t            # X_fan = a*s + b
    A=a[0]**2+a[1]**2; B=2*(a[0]*b[0]+a[1]*b[1]); Cc=b[0]**2+b[1]**2-Ro**2
    disc=B*B-4*A*Cc
    if disc<0: return None
    s=(-B-np.sqrt(disc))/(2*A)     # nearer intersection
    X=a*s+b
    return np.rad2deg(np.arctan2(X[1],X[0]))%360, X[2]
ok=[cyl_coords(q) for q in root4]; root4=np.array([q for q,o in zip(root4,ok) if o is not None]); cc=np.array([o for o in ok if o is not None]); print('valid',len(cc),'of',len(ok))
print('blade-4 root line on the cylinder (az deg, z units):'); print(np.round(cc[::3],1))
def proj_cyl(az,z):
    a=np.deg2rad(az); X=np.c_[Ro*np.cos(a),Ro*np.sin(a),z]
    return project(X,R,t,f)
pred={k:proj_cyl(cc[:,0]+60*k,cc[:,1]) for k in (1,2,3)}     # blade 3, 2, 1
np.save('root_pred.npy',pred,allow_pickle=True)
C=np.load('cont_fan_final.npy')
u0,v0,u1,v1=440,330,700,670; s=5
c=im[v0:v1,u0:u1].astype(np.float32); c=np.clip((c-30)/(245-30),0,1)*255
c=cv2.resize(c.astype(np.uint8),None,fx=s,fy=s,interpolation=cv2.INTER_CUBIC)
tr=lambda P:((np.asarray(P,float)-[u0,v0]+0.5)*s).astype(np.int32)
cv2.polylines(c,[tr(root4).reshape(-1,1,2)],False,(0,200,0),1,cv2.LINE_AA)
for k,col in ((1,(0,0,255)),(2,(255,0,0)),(3,(255,0,255))):
    cv2.polylines(c,[tr(pred[k]).reshape(-1,1,2)],False,col,1,cv2.LINE_AA)
# wall generators at the predicted ccw root ends, top circle and rim circle
for z,col in ((d['z_sil'],(0,255,255)),(-d['H_wall'],(0,128,255))):
    Q=proj_cyl(np.arange(0,360,0.5),np.full(720,z)); cv2.polylines(c,[tr(Q).reshape(-1,1,2)],True,col,1,cv2.LINE_AA)
cv2.imwrite('z_rootpred.png',c)
for k in (1,2,3): print('pred blade',4-k,'root: ccw end',pred[k][0].round(1),'cw-most traced',pred[k][-1].round(1))
