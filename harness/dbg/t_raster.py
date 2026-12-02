import sys, time, math
sys.path.insert(0,'/home/user/fan-cad/harness')
import numpy as np, cv2
import fanview as fv, synth
hub, blade, feats = synth.synthetic_parts(0)
parts = fv.parts_from_arrays(hub, blade, feats)
fan = fv.build_fan(parts)
print('tris', len(fan.f), 'lib', fv._load_lib(), fv._LIB_ERR)
W,H=1144,1572
# camera: tilt 30 deg, distance 380
def make_cam(W,H,f,tilt_deg,az_deg,dist,roll_deg=0,off=(0,0),elev_sign=1):
    e=math.radians(90-tilt_deg)*elev_sign; a=math.radians(az_deg)
    cdir=np.array([math.cos(e)*math.cos(a),math.cos(e)*math.sin(a),math.sin(e)])
    zc=-cdir; up=np.array([0,0,1.0]); xc=np.cross(zc,up); xc/=np.linalg.norm(xc); yc=np.cross(zc,xc)
    Rb=fv.rot_z(math.radians(roll_deg))@np.vstack((xc,yc,zc))
    t=np.array([off[0],off[1],dist])
    R=fv.ray_rot(t)@Rb
    return fv.Camera.from_Rt(f,(W-1)/2,(H-1)/2,R,t)
cam=make_cam(W,H,1.0*H,30,20,380,roll_deg=10,off=(-20,-40))
t=time.time(); idm,zb=fv.render_idz(fan,cam,(W,H)); print('C idz',time.time()-t)
t=time.time(); m=fv.render_silhouette(fan,cam,(W,H)); print('C sil',time.time()-t, m.mean()/255)
t=time.time(); idm2,zb2=fv.render_idz(fan,cam,(W,H),force_cv=True); print('cv idz',time.time()-t)
a=idm>=0; b=idm2>=0
print('C vs cv: iou',(a&b).sum()/(a|b).sum(), 'cv-only',(b&~a).sum(),'C-only',(a&~b).sum())
both=a&b; print('depth diff median',np.median(np.abs(zb[both]-zb2[both])), 'p99', np.quantile(np.abs(zb[both]-zb2[both]),.99))
t=time.time(); sh=fv.render_shaded(fan,cam,(W,H)); print('shaded',time.time()-t)
t=time.time(); ed=fv.model_edges(sh['depth'],sh['normals'],cam.mm_per_px()); print('edges',time.time()-t)
vis=cv2.cvtColor(sh['shade'],cv2.COLOR_GRAY2BGR); vis[ed==1]=(255,0,255); vis[ed==2]=(255,255,0); vis[ed==3]=(0,255,255)
cv2.imwrite('dbg/t_shaded.png',cv2.resize(vis,None,fx=0.6,fy=0.6,interpolation=cv2.INTER_AREA))
# supersample check + analytic disc area check
m3=fv.render_silhouette(fan,cam,(W,H),supersample=3); print('ss3 area',m3.sum()/255,'ss1 area',m.sum()/255)
# pixel-centre convention test: a square from (10.0..20.0) -> centres 10..20 inclusive = 11 px
sq=np.array([[[10,10,100],[20,10,100],[20,20,100]],[[10,10,100],[20,20,100],[10,20,100.0]]])
c0=fv.Camera(100,0,0,[0,0,0],[0,0,0]); msk=fv.render_silhouette(sq,c0,(40,40)); print('square px',msk.sum()/255,'(expect 121)', np.nonzero(msk.any(0))[0][[0,-1]])
# near-plane crossing test
cam_close=fv.Camera.from_Rt(500,99.5,99.5,np.eye(3),[0,0,5.0]); mk=fv.render_silhouette(fan,cam_close,(200,200)); print('crossing ok',mk.mean()/255)
# clustered
for cell in (1,2,4):
    cl=fan.clustered(cell); print('cluster',cell,len(cl.f))
t=time.time()
for i in range(20): fv.render_idz(fan.clustered(4),cam.scaled(0.125),(143,197),depth=False)
print('lowres render',(time.time()-t)/20)
tg=fv.MaskTarget(a); t=time.time(); cm=fv.compare(tg,fan,cam); print('compare',time.time()-t,cm['iou'],cm['sym'])
