import sys; sys.path.insert(0,'/home/user/fan-cad/work/edges01')
from common import *
import pickle
img = load_img(); C = np.array(json.load(open(SC+'/contour_fan.json')),float)
POLY = pickle.load(open(OUT+'/poly.pkl','rb'))
COL = dict(hub_over_blade=(60,60,255), blade_over_hub=(0,140,255), root_line=(0,235,255), blade_over_blade=(255,0,255), rim_face=(0,230,0), other=(255,220,0), marker_line=(255,90,60))
def vz(name,u0,v0,w,h,s,lo=110,hi=250,contour=True,tk=5):
    base = (255*np.clip((img[v0:v0+h,u0:u0+w].astype(np.float32)-lo)/(hi-lo),0,1)).astype(np.uint8)
    can = cv2.resize(base,(w*s,h*s),interpolation=cv2.INTER_CUBIC)
    if contour: draw_poly(can, C, u0,v0,s,(235,235,235),1,True)
    for P in POLY:
        p = P['_pts']
        if not ((p[:,0]>u0-2)&(p[:,0]<u0+w+2)&(p[:,1]>v0-2)&(p[:,1]<v0+h+2)).any(): continue
        for (x,y) in to_crop(p,u0,v0,s): cv2.circle(can,(int(round(x)),int(round(y))),1,COL[P['class']],-1,cv2.LINE_AA)
    for uu in range((u0//tk+1)*tk, u0+w, tk):
        x=int((uu-u0+0.5)*s-0.5); big=uu%10==0; cv2.line(can,(x,0),(x,10 if big else 4),(0,0,255),1)
        if big: cv2.putText(can,str(uu),(x+2,20),cv2.FONT_HERSHEY_SIMPLEX,0.38,(0,0,255),1,cv2.LINE_AA)
    for vv in range((v0//tk+1)*tk, v0+h, tk):
        y=int((vv-v0+0.5)*s-0.5); big=vv%10==0; cv2.line(can,(0,y),(10 if big else 4,y),(0,0,255),1)
        if big: cv2.putText(can,str(vv),(12,y+4),cv2.FONT_HERSHEY_SIMPLEX,0.38,(0,0,255),1,cv2.LINE_AA)
    os.makedirs(OUT+'/verify',exist_ok=True)
    cv2.imwrite(OUT+'/verify/%s.png'%name, can)
if __name__=='__main__':
    W = dict(v_root4=(350,650,60,65,14,140,250), v_patch3=(520,700,45,45,18,110,245), v_root3=(440,712,100,40,10,110,250), v_root2a=(590,618,45,50,14,130,250), v_root2b=(565,665,45,60,14,130,250),
             v_hob5=(335,500,60,100,9,150,255), v_hob0=(425,468,140,34,7,150,255), v_hob1=(565,495,60,135,7,150,255), v_b21=(605,610,45,26,20,110,255), v_patch4=(388,695,40,45,18,110,245))
    sel = sys.argv[1:] or list(W)
    for k in sel:
        u0,v0,w,h,s,lo,hi = W[k]; vz(k,u0,v0,w,h,s,lo,hi)
