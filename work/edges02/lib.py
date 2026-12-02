import os, json, numpy as np, cv2
cv2.setNumThreads(1)
PHOTO='/home/user/fan-cad/photos/02.png'
SCENE='/home/user/fan-cad/work/scene02'
OUT='/home/user/fan-cad/work/edges02'
def load():
    img=cv2.imread(PHOTO, cv2.IMREAD_COLOR)
    return img
def load_mask():
    m=cv2.imread(os.path.join(SCENE,'mask_fan.png'), cv2.IMREAD_GRAYSCALE)
    return (m>127).astype(np.uint8)
def Lchan(img):
    lab=cv2.cvtColor(img.astype(np.float32)/255.0, cv2.COLOR_BGR2Lab)
    return lab[...,0], lab[...,1], lab[...,2]
def crop_zoom(img, u0,v0,u1,v1, z=4, interp=cv2.INTER_LANCZOS4):
    u0=max(0,int(u0)); v0=max(0,int(v0)); u1=min(img.shape[1],int(u1)); v1=min(img.shape[0],int(v1))
    c=img[v0:v1,u0:u1]
    return cv2.resize(c,None,fx=z,fy=z,interpolation=interp), (u0,v0)
def to_zoom(pts, org, z):
    # full-res pixel-centre coords -> zoomed crop coords (pixel-centre convention)
    p=np.asarray(pts,float)
    return (p-np.array(org))*z + (z-1)/2.0
def draw_poly(canvas, pts, org, z, color, thick=1, closed=False):
    q=to_zoom(pts,org,z)
    q=np.round(q*16).astype(np.int32).reshape(-1,1,2)
    cv2.polylines(canvas,[q],closed,color,thick,cv2.LINE_AA,shift=4)
def grid(canvas, org, z, step=10, color=(90,90,90)):
    h,w=canvas.shape[:2]
    u0,v0=org
    for u in range((u0//step+1)*step, u0+w//z+1, step):
        x=int((u-u0)*z+(z-1)/2); cv2.line(canvas,(x,0),(x,h-1),color,1)
        if u%50==0: cv2.putText(canvas,str(u),(x+2,12),cv2.FONT_HERSHEY_SIMPLEX,0.4,(0,255,255),1,cv2.LINE_AA)
    for v in range((v0//step+1)*step, v0+h//z+1, step):
        y=int((v-v0)*z+(z-1)/2); cv2.line(canvas,(0,y),(w-1,y),color,1)
        if v%50==0: cv2.putText(canvas,str(v),(2,y-2),cv2.FONT_HERSHEY_SIMPLEX,0.4,(0,255,255),1,cv2.LINE_AA)
def atomic_write_json(path,obj):
    tmp=path+'.tmp'
    with open(tmp,'w') as f: json.dump(obj,f,indent=1)
    os.replace(tmp,path)
def atomic_imwrite(path,img):
    root,ext=os.path.splitext(path)
    tmp=root+'.tmp'+ext
    cv2.imwrite(tmp,img); os.replace(tmp,path)
