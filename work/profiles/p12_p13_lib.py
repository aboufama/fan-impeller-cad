"""Shared helpers for the photo 12 / 13 strip traces (agent p12_p13)."""
import os, json
import numpy as np, cv2
from scipy.interpolate import splprep, splev, UnivariateSpline
from scipy.ndimage import map_coordinates, gaussian_filter1d
cv2.setNumThreads(1)
P = '/home/user/fan-cad/photos/'
OUT = '/home/user/fan-cad/work/profiles/'

def load(name):
    im = cv2.imread(P + name)
    return im.astype(np.float32)

def resample_polyline(pts, step=0.5, smooth=0.0):
    """Arc-length parametrised smooth curve through pts; returns points, tangents, normals, s."""
    pts = np.asarray(pts, float)
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(pts, axis=0).T))]
    k = min(3, len(pts) - 1)
    tck, _ = splprep([pts[:, 0], pts[:, 1]], u=d, s=smooth, k=k)
    uu = np.linspace(0, d[-1], 4000)
    xy = np.array(splev(uu, tck)).T
    L = np.r_[0, np.cumsum(np.hypot(*np.diff(xy, axis=0).T))]
    s = np.arange(0, L[-1], step)
    u_s = np.interp(s, L, uu)
    xy = np.array(splev(u_s, tck)).T
    dxy = np.array(splev(u_s, tck, der=1)).T
    t = dxy / np.linalg.norm(dxy, axis=1, keepdims=True)
    n = np.stack([-t[:, 1], t[:, 0]], axis=1)   # +n = 90deg clockwise on screen from t (to the right of travel when v is down -> see note)
    return xy, t, n, s

def straighten(img, xy, n, half=30.0, dn=0.25):
    """Sample img along normals: out[i, j] = img at xy[i] + off[j]*n[i]. img HxWxC float."""
    off = np.arange(-half, half + 1e-9, dn)
    X = xy[:, 0][:, None] + off[None, :] * n[:, 0][:, None]
    Y = xy[:, 1][:, None] + off[None, :] * n[:, 1][:, None]
    if img.ndim == 2:
        return map_coordinates(img, [Y, X], order=3, mode='nearest'), off
    out = np.stack([map_coordinates(img[..., c], [Y, X], order=3, mode='nearest') for c in range(img.shape[2])], axis=-1)
    return out, off

def whiteness(img_bgr):
    """Low-chroma brightness: min(B,G,R) (white plastic high; skin, tan bench, navy low)."""
    return img_bgr.min(axis=2)

def lab(img_bgr):
    return cv2.cvtColor(np.clip(img_bgr, 0, 255).astype(np.uint8), cv2.COLOR_BGR2LAB).astype(np.float32)

def save_json_atomic(path, obj):
    tmp = path + '.tmp'
    with open(tmp, 'w') as f:
        json.dump(obj, f, indent=1)
    os.replace(tmp, path)

SEEDS = {
 '12': [(446,600),(456,625),(466,650),(478,678),(490,705),(502,730),(511,755),(516,780),(517,805),(518,825),(522,845)],
 '13': [(437,735),(446,760),(457,785),(469,810),(482,835),(495,858),(506,880),(515,905),(522,930),(527,955),(532,980)],
}
