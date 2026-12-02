import numpy as np, cv2
from fit3d import *
from hub1 import im
res=np.load('fit3d_results.npy',allow_pickle=True).item()
def render(key,out,box=(350,300,680,660),s=4,extra=None):
    p=res[key]; f=key[0]*H_img
    R=rot(p[0],p[1]); t=p[2:5]
    cs=circles(p,key[1])
    u0,v0,u1,v1=box
    c=im[v0:v1,u0:u1].astype(np.float32); c=np.clip((c-60)/(250-60),0,1)*255
    c=cv2.resize(c.astype(np.uint8),None,fx=s,fy=s,interpolation=cv2.INTER_CUBIC)
    cols={'floor_far':(255,0,255),'boss_base_near':(0,0,255),'boss_top':(0,200,0),'bore':(255,128,0),'sil':(0,255,255),'rim':(0,128,255),'recess_top_soft':(255,255,0)}
    a=np.linspace(0,2*np.pi,721)
    for k,col in cols.items():
        Rr,z=cs[k]
        X=np.c_[Rr*np.cos(a),Rr*np.sin(a),np.full(len(a),z)]
        Q=((project(X,R,t,f)-[u0,v0]+0.5)*s).astype(np.int32)
        cv2.polylines(c,[Q.reshape(-1,1,2)],True,col,1,cv2.LINE_AA)
    if extra:
        for (Rr,z,col) in extra:
            X=np.c_[Rr*np.cos(a),Rr*np.sin(a),np.full(len(a),z)]
            Q=((project(X,R,t,f)-[u0,v0]+0.5)*s).astype(np.int32)
            cv2.polylines(c,[Q.reshape(-1,1,2)],True,col,1,cv2.LINE_AA)
    # axis
    X=np.array([[0,0,0],[0,0,10.0],[0,0,-30.0]]); Q=((project(X,R,t,f)-[u0,v0]+0.5)*s).astype(int)
    cv2.line(c,tuple(int(x) for x in Q[0]),tuple(int(x) for x in Q[1]),(0,0,255),1,cv2.LINE_AA); cv2.line(c,tuple(int(x) for x in Q[0]),tuple(int(x) for x in Q[2]),(255,0,0),1,cv2.LINE_AA)
    cv2.imwrite(out,c)
if __name__=='__main__':
    render((1.0,True),'h_fit3d_f10.png')
    # rim residuals per segment
    from fit3d import pts
    for key in ((0.7,True),(1.0,True),(1.4,True),(1.0,False)):
        p=res[key]; f=key[0]*H_img; R=rot(p[0],p[1]); t=p[2:5]; cs=circles(p,key[1])
        e=circle_ellipse(*cs['rim'],R,t,f)
        print(key,[ (k,ell_dist(e,pts[k])[0].mean().round(2), np.abs(ell_dist(e,pts[k])[0]).max().round(2)) for k in ('rim_right_upper','rim_right_lower','rim_bottom')])
