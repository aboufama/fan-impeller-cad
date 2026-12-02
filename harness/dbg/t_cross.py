import sys; sys.path.insert(0,'/home/user/fan-cad/harness')
import numpy as np, cv2, fanview as fv, synth
hub, blade, feats = synth.synthetic_parts(0)
fan = fv.build_fan(fv.parts_from_arrays(hub, blade, feats))
cam=fv.Camera.from_Rt(100,99.5,99.5,fv.rodrigues([2.0,0,0]),[0,10,20.0])
Xc=cam.to_cam(fan.v); print('z range',Xc[:,2].min(),Xc[:,2].max())
m1=fv.render_silhouette(fan,cam,(200,200)); i2,z2=fv.render_idz(fan,cam,(200,200),force_cv=True)
print('cover C',m1.mean()/255,'cv',(i2>=0).mean())
cv2.imwrite('dbg/t_cross.png',np.hstack([m1,((i2>=0)*255).astype(np.uint8)]))
