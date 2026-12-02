import os, json, numpy as np, cv2
cv2.setNumThreads(1)
OUT = os.path.dirname(os.path.abspath(__file__))
SC = '/home/user/fan-cad/work/scene01'
PHOTO = '/home/user/fan-cad/photos/01.png'
def load_img():
    return cv2.imread(PHOTO, cv2.IMREAD_COLOR)
def load_mask():
    return cv2.imread(os.path.join(SC, 'mask_fan.png'), cv2.IMREAD_GRAYSCALE)
def load_L(img=None):
    if img is None: img = load_img()
    lab = cv2.cvtColor(img.astype(np.float32)/255., cv2.COLOR_BGR2Lab)
    return lab[..., 0]  # 0..100
def crop_up(img, u0, v0, w, h, s, interp=cv2.INTER_LANCZOS4):
    c = img[v0:v0+h, u0:u0+w]
    return cv2.resize(c, (w*s, h*s), interpolation=interp)
def to_crop(pts, u0, v0, s):
    # full-res px (pixel centre origin) -> upscaled crop px
    p = np.asarray(pts, float)
    return np.stack([(p[:,0]-u0+0.5)*s-0.5, (p[:,1]-v0+0.5)*s-0.5], 1)
def draw_poly(can, pts, u0, v0, s, col, th=1, closed=False):
    q = to_crop(pts, u0, v0, s)
    q = np.round(q*16).astype(np.int32)
    cv2.polylines(can, [q.reshape(-1,1,2)], closed, col, th, cv2.LINE_AA, shift=4)
def save_json(path, obj):
    tmp = path + '.tmp'
    with open(tmp, 'w') as f: json.dump(obj, f, indent=1)
    os.replace(tmp, path)
