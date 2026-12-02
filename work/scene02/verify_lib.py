# Independent helpers for the adversarial verification of scene02 (photo 02).
import cv2, numpy as np, json, os
cv2.setNumThreads(1)
PHOTO='/home/user/fan-cad/photos/02.png'
D='/home/user/fan-cad/work/scene02/'
def photo():
    return cv2.imread(PHOTO, cv2.IMREAD_COLOR)
def to_up(pts, x0, y0, s):
    # full-res pixel-centre coords -> coords in an s-times upscaled crop starting at pixel (x0,y0)
    p=np.asarray(pts,float)
    return (p-[x0,y0]+0.5)*s-0.5
def crop_up(img, x0,y0,x1,y1,s, interp=cv2.INTER_LANCZOS4):
    H,W=img.shape[:2]
    x0=max(0,int(x0)); y0=max(0,int(y0)); x1=min(W,int(x1)); y1=min(H,int(y1))
    c=cv2.resize(img[y0:y1,x0:x1],None,fx=s,fy=s,interpolation=interp)
    return c,(x0,y0)
def poly(canvas, pts, x0,y0,s,color,closed=False,thick=1):
    p=to_up(pts,x0,y0,s)
    q=np.round(p*16).astype(np.int32).reshape(-1,1,2)
    cv2.polylines(canvas,[q],closed,color,thick,cv2.LINE_AA,shift=4)
def dots(canvas, pts, x0,y0,s,color,r=1.5):
    p=to_up(pts,x0,y0,s)
    for a,b in p:
        cv2.circle(canvas,(int(round(a*16)),int(round(b*16))),int(r*16),color,-1,cv2.LINE_AA,shift=4)
def ell_pts(e,n=720,t=None):
    if t is None: t=np.linspace(0,2*np.pi,n,endpoint=False)
    th=np.deg2rad(e['theta_deg'])
    x=e['a']*np.cos(t); y=e['b']*np.sin(t)
    return np.stack([e['cx']+x*np.cos(th)-y*np.sin(th), e['cy']+x*np.sin(th)+y*np.cos(th)],1)
def atomic_json(obj,path,indent=1):
    def conv(o):
        if isinstance(o,np.floating): return float(o)
        if isinstance(o,np.integer): return int(o)
        if isinstance(o,np.ndarray): return o.tolist()
        raise TypeError(type(o))
    tmp=path+'.tmp_verify'
    with open(tmp,'w') as f: json.dump(obj,f,default=conv,indent=indent)
    os.replace(tmp,path)
def atomic_png(img,path):
    tmp=path+'.tmp_verify.png'
    cv2.imwrite(tmp,img); os.replace(tmp,path)
def sample(img, pts, order=3):
    from scipy.ndimage import map_coordinates
    pts=np.asarray(pts,float)
    if img.ndim==2:
        return map_coordinates(img,[pts[...,1],pts[...,0]],order=order,mode='nearest')
    return np.stack([map_coordinates(img[...,k],[pts[...,1],pts[...,0]],order=order,mode='nearest') for k in range(img.shape[2])],-1)
