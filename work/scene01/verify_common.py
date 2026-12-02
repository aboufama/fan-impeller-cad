import cv2, numpy as np, json, os
cv2.setNumThreads(1)
D='/home/user/fan-cad/work/scene01/'
IM=cv2.imread('/home/user/fan-cad/photos/01.png')
H,W=IM.shape[:2]
def crop_up(u0,v0,u1,v1,S=5,img=None):
    """upscaled crop; returns image and function mapping full-res (u,v)->crop px"""
    img=IM if img is None else img
    u0=max(0,int(u0)); v0=max(0,int(v0)); u1=min(W,int(u1)); v1=min(H,int(v1))
    c=img[v0:v1,u0:u1]
    big=cv2.resize(c,None,fx=S,fy=S,interpolation=cv2.INTER_LANCZOS4)
    def tf(p):
        p=np.asarray(p,float)
        return np.c_[(p[...,0]-u0+0.5)*S-0.5,(p[...,1]-v0+0.5)*S-0.5]
    return big,tf
def poly(big,tf,pts,col,closed=False,th=1):
    q=np.round(tf(np.asarray(pts))*16).astype(np.int32)
    cv2.polylines(big,[q],closed,col,th,cv2.LINE_AA,shift=4)
def dots(big,tf,pts,col,r=1):
    for q in tf(np.asarray(pts).reshape(-1,2)):
        cv2.circle(big,(int(round(q[0]*16)),int(round(q[1]*16))),int(r*16),col,-1,cv2.LINE_AA,shift=4)
def atomic_json(obj,path,**kw):
    tmp=path+'.tmp_verify'
    with open(tmp,'w') as fh: json.dump(obj,fh,**kw)
    os.replace(tmp,path)
def atomic_png(img,path):
    tmp=path+'.tmp_verify.png'
    cv2.imwrite(tmp,img); os.replace(tmp,path)
