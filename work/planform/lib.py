import os, json, numpy as np, cv2
cv2.setNumThreads(1)
ROOT='/home/user/fan-cad'
W=ROOT+'/work'
OUT=W+'/planform'
def img(n): return cv2.imread(f'{ROOT}/photos/{n}.png')
def jl(p): return json.load(open(p))
def save_json(obj, path):
    tmp=path+'.tmp'
    with open(tmp,'w') as f: json.dump(obj,f,indent=1)
    os.replace(tmp,path)
def pose02(fkey='1.0'):
    s=jl(W+'/scene02/scale.json')['per_focal_length'][fkey]
    cols=np.array(s['pose']['R_columns_ex_ey_ez'])   # list of columns
    R=cols.T
    return dict(f=s['f_px'], R=R, t=np.array(s['pose']['t_mm']), pp=(399.5,561.5), n=R[:,2])
def pose05():
    s=jl(W+'/scene05/scene.json')['baseline_pose']
    R=np.array(s['rotation_fan_to_camera'])
    return dict(f=s['f_px'], R=R, t=np.array(s['translation_mm']), pp=(476.5,679.5), n=R[:,2])
def rectifier(n, f, pp):
    """returns function mapping px (N,2) -> plane coords (unit plane distance) ; plane normal n (camera coords).
    in-plane basis: e1 = closest to image +u, e2 = n x e1 flipped so that it points to image +v (down) => coordinates are
    'as seen in the image' (x right, y down), i.e. NOT mirrored when viewed from the camera side."""
    n=np.asarray(n,float); n=n/np.linalg.norm(n)
    if n[2]>0: n=-n      # normal pointing toward the camera
    e1=np.array([1.,0,0])-n[0]*n; e1/=np.linalg.norm(e1)
    e2=np.cross(n,e1)
    if e2[1]<0: e2=-e2
    def rect(uv):
        uv=np.atleast_2d(np.asarray(uv,float))
        r=np.c_[(uv[:,0]-pp[0])/f,(uv[:,1]-pp[1])/f,np.ones(len(uv))]
        X=r/(r@n)[:,None]*(-1.0)   # plane n.X = -1  (in front of camera since n points to camera)
        return np.c_[X@e1,X@e2]
    def unrect(xy):
        xy=np.atleast_2d(np.asarray(xy,float))
        # point on plane: X = x e1 + y e2 + c n with n.X=-1 -> c=-1
        X=xy[:,:1]*e1+xy[:,1:2]*e2-n
        return np.c_[f*X[:,0]/X[:,2]+pp[0], f*X[:,1]/X[:,2]+pp[1]]
    return rect, unrect
def crop_up(im, x0,y0,x1,y1, k=4):
    c=im[y0:y1,x0:x1]
    return cv2.resize(c,None,fx=k,fy=k,interpolation=cv2.INTER_LANCZOS4)
def draw_poly(canvas, pts, x0,y0,k, color, closed=False, thick=1):
    p=((np.asarray(pts,float)-[x0,y0]+0.5)*k-0.5)
    cv2.polylines(canvas,[np.round(p*16).astype(np.int32)],closed,color,thick,cv2.LINE_AA,shift=4)
