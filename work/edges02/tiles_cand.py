import sys; sys.path.insert(0,'/home/user/fan-cad/work/edges02')
from lib import *
import pickle
img=load()
cands=pickle.load(open('cands.pkl','rb'))
cont=np.array(json.load(open(SCENE+'/contour_fan.json'))['points']) if 'points' in json.load(open(SCENE+'/contour_fan.json')) else None
COL={('edge','L_s1.0'):(0,255,255),('edge','L_s2.0'):(0,140,255),('edge','Ln_s1.2'):(0,255,0),('dark_line','L_s1.2'):(255,255,0),('bright_line','L_s1.2'):(255,0,255)}
def tile(name,u0,v0,u1,v1,z,kinds=None,minstr=None,ids=True):
    c,org=crop_zoom(img,u0,v0,u1,v1,z)
    c=(c*0.75).astype(np.uint8)
    grid(c,org,z,10,(70,70,70))
    if cont is not None: draw_poly(c,cont,org,z,(255,80,80),1,True)
    for cd in cands:
        if kinds and (cd['kind'],cd['src']) not in kinds: continue
        p=cd['pts']
        if p[:,0].max()<u0 or p[:,0].min()>u1 or p[:,1].max()<v0 or p[:,1].min()>v1: continue
        col=COL[(cd['kind'],cd['src'])]
        draw_poly(c,p,org,z,col,1)
        if ids:
            inside=(p[:,0]>=u0)&(p[:,0]<u1)&(p[:,1]>=v0)&(p[:,1]<v1)
            if inside.any():
                q=p[inside][inside.sum()//2]; qz=to_zoom(q,org,z)
                cv2.putText(c,str(cd['id']),(int(qz[0])+3,int(qz[1])-3),cv2.FONT_HERSHEY_SIMPLEX,0.42,col,1,cv2.LINE_AA)
    cv2.imwrite(name,c)
if __name__=='__main__':
    name=sys.argv[1]; u0,v0,u1,v1,z=map(int,sys.argv[2:7])
    sel=sys.argv[7] if len(sys.argv)>7 else 'all'
    kinds=None
    if sel=='edges': kinds=[('edge','L_s1.0'),('edge','L_s2.0'),('edge','Ln_s1.2')]
    if sel=='e1': kinds=[('edge','L_s1.0')]
    if sel=='e2': kinds=[('edge','L_s2.0')]
    if sel=='en': kinds=[('edge','Ln_s1.2')]
    if sel=='lines': kinds=[('dark_line','L_s1.2'),('bright_line','L_s1.2')]
    tile(name,u0,v0,u1,v1,z,kinds)
