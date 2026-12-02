from verify_edge import *
import sys
def zoom(u0,v0,u1,v1,S,name,contf='contour_fan.json',clahe=True,draw=True,polys=None,pts=None,grid=10):
    im=img()
    c=im[v0:v1,u0:u1]
    if clahe:
        lab=cv2.cvtColor(c,cv2.COLOR_BGR2LAB)
        cl=cv2.createCLAHE(clipLimit=3.0,tileGridSize=(2,2))
        lab[:,:,0]=cl.apply(lab[:,:,0]); c=cv2.cvtColor(lab,cv2.COLOR_LAB2BGR)
    e=cv2.resize(c,None,fx=S,fy=S,interpolation=cv2.INTER_LANCZOS4)
    outs=[e.copy()]
    if draw:
        o=e.copy()
        if contf:
            P=np.array(json.load(open(D+contf))['points'])
            draw_poly(o,np.vstack([P,P[:1]]),u0,v0,S,(0,255,0),False,1)
        if polys:
            for p,col,closed in polys: draw_poly(o,np.asarray(p,float),u0,v0,S,col,closed,1)
        if pts:
            for p,col,r in pts: draw_pts(o,np.asarray(p,float).reshape(-1,2),u0,v0,S,col,r)
        outs.append(o)
    for o in outs:
        for u in range((u0//grid+1)*grid,u1,grid):
            x=int((u-u0+0.5)*S); cv2.line(o,(x,0),(x,6),(0,255,255),1); cv2.putText(o,str(u),(x+2,14),cv2.FONT_HERSHEY_SIMPLEX,0.38,(0,255,255),1)
        for v in range((v0//grid+1)*grid,v1,grid):
            y=int((v-v0+0.5)*S); cv2.line(o,(0,y),(6,y),(0,255,255),1); cv2.putText(o,str(v),(8,y+4),cv2.FONT_HERSHEY_SIMPLEX,0.38,(0,255,255),1)
    for i,o in enumerate(outs): cv2.imwrite(D+'verify_tiles/%s_%d.png'%(name,i),o)
if __name__=='__main__':
    a=sys.argv[1:]
    u0,v0,u1,v1,S=map(int,a[:5]); name=a[5]; clahe=(len(a)<7 or a[6]!='0')
    zoom(u0,v0,u1,v1,S,name,clahe=clahe)
