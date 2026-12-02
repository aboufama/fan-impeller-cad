import sys; sys.path.insert(0,'/home/user/fan-cad/work/edges02')
from lib import *
PAL=[(0,0,255),(0,200,0),(255,0,0),(0,200,255),(255,0,255),(255,200,0),(0,128,255),(180,0,180),(0,255,160),(128,128,255)]
def check(name,polys,u0,v0,u1,v1,z,side_by_side=True,labels=True,dots=False,enh=False,img=None):
    img=load() if img is None else img
    if enh:
        L,a,b=Lchan(img); bl=cv2.GaussianBlur(L,(0,0),10); sd=np.sqrt(cv2.GaussianBlur((L-bl)**2,(0,0),10))+1.5
        img=cv2.cvtColor(np.clip(128+60*(L-bl)/sd,0,255).astype(np.uint8),cv2.COLOR_GRAY2BGR)
    c,org=crop_zoom(img,u0,v0,u1,v1,z); raw=c.copy(); grid(raw,org,z,10,(120,120,120)); grid(c,org,z,10,(120,120,120))
    for k,(nm,p) in enumerate(polys.items()):
        p=np.asarray(p,float)
        if p[:,0].max()<u0 or p[:,0].min()>u1 or p[:,1].max()<v0 or p[:,1].min()>v1: continue
        col=PAL[k%len(PAL)]
        if dots:
            for q in to_zoom(p,org,z): cv2.circle(c,(int(round(q[0])),int(round(q[1]))),1,col,-1)
        else: draw_poly(c,p,org,z,col,1)
        if labels:
            ins=(p[:,0]>=u0)&(p[:,0]<u1)&(p[:,1]>=v0)&(p[:,1]<v1)
            if ins.any():
                q=to_zoom(p[ins][ins.sum()//2],org,z)
                cv2.putText(c,nm,(int(q[0])+4,int(q[1])-4),cv2.FONT_HERSHEY_SIMPLEX,0.4,col,1,cv2.LINE_AA)
    out=np.hstack([raw,c]) if side_by_side and raw.shape[1]*2<=1900 else (np.vstack([raw,c]) if side_by_side else c)
    cv2.imwrite(name,out)
