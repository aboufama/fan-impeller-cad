import os
os.environ.setdefault("OMP_NUM_THREADS","1"); os.environ.setdefault("OPENBLAS_NUM_THREADS","1")
import numpy as np, cv2, json
cv2.setNumThreads(1)
D='/home/user/fan-cad/work/scene05/'
PHOTO='/home/user/fan-cad/photos/05.png'
def img():
    return cv2.imread(PHOTO, cv2.IMREAD_COLOR)
def Lab():
    return cv2.cvtColor(img(), cv2.COLOR_BGR2LAB).astype(np.float32)
def crop_up(im, u0, v0, u1, v1, s, interp=cv2.INTER_LANCZOS4):
    c = im[v0:v1, u0:u1]
    return cv2.resize(c, None, fx=s, fy=s, interpolation=interp)
def to_crop(p, u0, v0, s):
    # full-res pixel centre coords -> upscaled crop pixel coords (pixel centres at integers)
    p = np.asarray(p, float)
    return (p - [u0, v0] + 0.5) * s - 0.5
def draw_poly(c, pts, u0, v0, s, col, closed=False, th=1):
    q = to_crop(pts, u0, v0, s)
    q = np.round(q*16).astype(np.int32).reshape(-1,1,2)
    cv2.polylines(c, [q], closed, col, th, cv2.LINE_AA, shift=4)
def draw_pts(c, pts, u0, v0, s, col, r=2):
    q = to_crop(pts, u0, v0, s)
    for x,y in q:
        cv2.circle(c, (int(round(x*16)), int(round(y*16))), r*16, col, -1, cv2.LINE_AA, shift=4)
def atomic_json(path, obj, indent=1):
    tmp = path + '.tmp_verify'
    with open(tmp,'w') as f: json.dump(obj, f, indent=indent)
    os.replace(tmp, path)
def atomic_png(path, im):
    tmp = path + '.tmp_verify.png'
    cv2.imwrite(tmp, im)
    os.replace(tmp, path)
