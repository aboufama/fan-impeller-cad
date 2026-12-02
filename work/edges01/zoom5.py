import sys; sys.path.insert(0,'/home/user/fan-cad/work/edges01')
from common import *
import ellfit
img = load_img().astype(np.float32); L = load_L()
p = np.load(OUT+'/ell_sil.npy')
hub = json.load(open(SC+'/hub.json')); E = [f for f in hub['features'] if f['name']=='wall_silhouette_far'][0]
p0 = [E['cx'],E['cy'],E['a'],E['b'],np.deg2rad(E['theta_deg'])]
t = np.linspace(0,2*np.pi,3000)
C = np.array(json.load(open(SC+'/contour_fan.json')),float)
def z(name,u0,v0,w,h,s,lo,hi,g=1.0):
    base = L[v0:v0+h,u0:u0+w]; base = (255*np.clip((base-lo)/(hi-lo),0,1)**g).astype(np.uint8)
    can = cv2.cvtColor(cv2.resize(base,(w*s,h*s),interpolation=cv2.INTER_CUBIC),cv2.COLOR_GRAY2BGR)
    draw_poly(can, ellfit.ell_pts(p,t), u0,v0,s,(0,255,0),1)
    draw_poly(can, ellfit.ell_pts(p0,t), u0,v0,s,(0,160,255),1)
    draw_poly(can, C, u0,v0,s,(255,0,255),1,True)
    for uu in range((u0//10+1)*10, u0+w, 10):
        x=int((uu-u0+0.5)*s-0.5); cv2.line(can,(x,0),(x,8),(0,0,255),1); cv2.putText(can,str(uu),(x+2,18),cv2.FONT_HERSHEY_SIMPLEX,0.38,(0,0,255),1,cv2.LINE_AA)
    for vv in range((v0//10+1)*10, v0+h, 10):
        y=int((vv-v0+0.5)*s-0.5); cv2.line(can,(0,y),(8,y),(0,0,255),1); cv2.putText(can,str(vv),(10,y+4),cv2.FONT_HERSHEY_SIMPLEX,0.38,(0,0,255),1,cv2.LINE_AA)
    cv2.imwrite(OUT+'/verify/%s.png'%name, can)
z('e_right',596,540,50,90,10,58,95)
z('e_left',335,500,60,100,9,70,95)
z('e_top',425,466,140,36,7,80,98)
z('e_right_top',560,490,60,60,10,78,96)
