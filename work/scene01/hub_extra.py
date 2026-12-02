import cv2, numpy as np, json
from scipy import ndimage as ndi
from ell import *
from hubtrace2 import fit_constrained
im=cv2.imread('/home/user/fan-cad/photos/01.png')
lab=cv2.cvtColor(im,cv2.COLOR_BGR2LAB).astype(np.float32); L=lab[...,0]; A=lab[...,1]-128; B=lab[...,2]-128
F=np.load('hub_fits2d.npy',allow_pickle=True).item()
pt=F['recess_top_edge']['p']; pf=F['recess_floor_edge']['p']; pb=F['boss_base']['p']
Ls=cv2.GaussianBlur(L,(0,0),1.0)
# ---- shoulder_inner: onset of shading/highlight outward from the flat annular face
pts=[]
for t in np.arange(0,360,2.0):
    if 48<=t<=102: continue                      # handwriting
    aa=np.arange(98,131,0.5)
    P=np.array([ellipse_points((pt[0],pt[1],a_,a_*pt[3]/pt[2],pt[4]),np.radians([t]))[0] for a_ in aa])
    prof=ndi.map_coordinates(Ls,[P[:,1],P[:,0]],order=1)
    pl=np.median(prof[(aa>=100)&(aa<=108)])
    dev=np.abs(prof-pl)>3.0
    for i in range(len(aa)-4):
        if aa[i]>=108 and dev[i:i+4].all():
            pts.append((P[i,0],P[i,1],t,aa[i])); break
pts=np.array(pts)
print('shoulder_inner onset points',len(pts),'a-equivalent median',np.median(pts[:,3]),'IQR',np.percentile(pts[:,3],[25,75]))
p_si,sel,d,tt=fit_constrained(pts[:,:2],(pt[0],pt[1],116.0),pt[3]/pt[2],pt[4],thr=3.0)
print('shoulder_inner fit',p_si.round(2),'n',sel.sum(),'rms',np.sqrt((d[sel]**2).mean()).round(2),'cov',arc_coverage(tt,sel))
np.save('shoulder_inner.npy',dict(p=p_si,pts=pts[sel,:2],rms=float(np.sqrt((d[sel]**2).mean())),cov=arc_coverage(tt,sel),n=int(sel.sum())),allow_pickle=True)
# ---- dimples on the recessed floor
hp=L-cv2.GaussianBlur(L,(0,0),4)
yy,xx=np.mgrid[0:L.shape[0],0:L.shape[1]]
def rho(p,x,y):
    th=np.radians(p[4]); ct,st=np.cos(th),np.sin(th)
    X=(x-p[0])*ct+(y-p[1])*st; Y=-(x-p[0])*st+(y-p[1])*ct
    return np.hypot(X/p[2],Y/p[3])
r_floor=rho(pf,xx,yy); r_boss=rho(pb,xx,yy)
zone=(r_floor<0.93)&(r_boss>1.12)
cand=(hp<-5)&zone
lb,n=ndi.label(cand,structure=np.ones((3,3)))
dimples=[]
for i in range(1,n+1):
    m=lb==i; ar=int(m.sum())
    if 3<=ar<=80:
        w=-hp[m]; ys,xs=np.nonzero(m)
        dimples.append(dict(u=float((xs*w).sum()/w.sum()),v=float((ys*w).sum()/w.sum()),area_px=ar,depth_L=float(hp[m].min()),rho_floor=float(r_floor[m].mean())))
for dmp in dimples: print('dimple',{k:round(v,2) for k,v in dmp.items()}, 'angle about floor centre', round(float(np.degrees(np.arctan2(dmp['v']-pf[1],dmp['u']-pf[0]))),1))
json.dump(dimples,open('dimples_tmp.json','w'))
# ---- handwriting / ink marks on hub (outside the recess, inside the hub outline)
ps=F['wall_silhouette_far']['p']
ink=(L<150)&(np.hypot(A,B)<14)&(rho((ps[0],ps[1]+12,ps[2]+6,ps[3]+14,ps[4]),xx,yy)<1.0)&(rho(pt,xx,yy)>1.03)&(yy>630)&(yy<712)
lb,n=ndi.label(ndi.binary_dilation(ink,iterations=2))
marks=[]
for i,sl in enumerate(ndi.find_objects(lb)):
    ar=int((ink&(lb==i+1)).sum())
    if ar>=4: marks.append(dict(bbox=[int(sl[1].start),int(sl[0].start),int(sl[1].stop-1),int(sl[0].stop-1)],ink_px=ar))
for m in marks: print('ink mark',m)
json.dump(marks,open('inkmarks_tmp.json','w'))
# ---- right limb line
rl=np.load('right_limb_pts.npy'); rl=rl[(rl[:,1]<=612)&(np.abs(rl[:,0]-615.2)<1.0)]
k=np.polyfit(rl[:,1],rl[:,0],1); print('right limb: u = %.4f v + %.2f, n=%d rms=%.2f'%(k[0],k[1],len(rl),(rl[:,0]-np.polyval(k,rl[:,1])).std()), 'points',[np.polyval(k,588),588],[np.polyval(k,612),612])
