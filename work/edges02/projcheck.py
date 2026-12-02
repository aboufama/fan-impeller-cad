import sys; sys.path.insert(0,'/home/user/fan-cad/work/edges02')
from lib import *
from pose import *
img=load(); P=load_pose()
u0,v0,u1,v1,z=255,300,545,545,5
c,org=crop_zoom(img,u0,v0,u1,v1,z); grid(c,org,z,10,(90,90,90))
th=np.radians(np.arange(0,360.5,0.5))
cols={0:(0,255,0),-4:(0,200,255),-10:(255,0,255),-14.4:(255,255,0),-20:(255,0,0),-26.44:(0,0,255),-29.75:(0,128,255),-35:(128,0,255)}
for zz,col in cols.items():
    X=np.stack([P['r_wall']*np.cos(th),P['r_wall']*np.sin(th),np.full_like(th,zz)],1)
    draw_poly(c,project(P,X),org,z,col,1)
    q=to_zoom(project(P,X[[540]]),org,z)[0]   # az 270
    cv2.putText(c,f'z={zz}',(int(q[0]),int(q[1])),cv2.FONT_HERSHEY_SIMPLEX,0.4,col,1,cv2.LINE_AA)
# azimuth lines every 30 deg from z=-4 to rim
for azd in range(-180,180,15):
    a=np.radians(azd); zs=np.linspace(-2,-30,20)
    X=np.stack([np.full_like(zs,P['r_wall']*np.cos(a)),np.full_like(zs,P['r_wall']*np.sin(a)),zs],1)
    # visibility: outward normal dot view
    C=-P['R'].T@P['t']; nrm=np.array([np.cos(a),np.sin(a),0]); vis=(C-X[0])@nrm>0
    if vis:
        draw_poly(c,project(P,X),org,z,(200,200,200),1)
        q=to_zoom(project(P,X[[0]]),org,z)[0]
        cv2.putText(c,str(azd),(int(q[0])-8,int(q[1])-4),cv2.FONT_HERSHEY_SIMPLEX,0.38,(255,255,255),1,cv2.LINE_AA)
cv2.imwrite('z_projcheck.png',c)
