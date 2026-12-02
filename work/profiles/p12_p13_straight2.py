import sys, numpy as np, cv2
sys.path.insert(0,'/home/user/fan-cad/work/profiles')
from p12_p13_lib import *
for ph in ['12','13']:
    im = load(ph+'.png')
    d = np.load(OUT+f'p{ph}_straight1.npz')
    xy, n, s = d['xy'], d['n'], d['s']
    # resample every 0.125 px along and across -> 8x
    from scipy.interpolate import interp1d
    s8 = np.arange(s[0], s[-1], 0.125)
    xy8 = np.stack([np.interp(s8, s, xy[:,0]), np.interp(s8, s, xy[:,1])],1)
    n8 = np.stack([np.interp(s8, s, n[:,0]), np.interp(s8, s, n[:,1])],1)
    n8 /= np.linalg.norm(n8,axis=1,keepdims=True)
    S, off = straighten(im, xy8, n8, half=30, dn=0.125)
    vis = np.clip(S,0,255).astype(np.uint8).transpose(1,0,2)   # rows=across (top=-n = image right side), cols = along
    for (a,b,tag) in [(0,100,'a'),(90,190,'b'),(180,290,'c')]:
        i0,i1 = int(a/0.125), min(int(b/0.125), vis.shape[1])
        v = vis[:, i0:i1].copy()
        for sv in range(a, b, 10):
            x = int((sv-a)/0.125); cv2.line(v,(x,0),(x,8),(0,255,255),1)
            cv2.putText(v,str(sv),(x+2,20),cv2.FONT_HERSHEY_SIMPLEX,0.45,(0,255,255),1)
        for o in range(-30,31,10):
            y=int((o+30)/0.125); cv2.line(v,(0,y),(8,y),(0,255,255),1)
            cv2.putText(v,str(o),(10,y+4),cv2.FONT_HERSHEY_SIMPLEX,0.4,(0,255,255),1)
        cv2.imwrite(OUT+f'p{ph}_straight2_{tag}.png', v)
        print(ph, tag, v.shape)
