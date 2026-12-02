import sys, numpy as np, cv2
sys.path.insert(0,'/home/user/fan-cad/work/profiles')
from p12_p13_lib import *
for ph in ['12','13']:
    im = load(ph+'.png')
    seeds = np.array(SEEDS[ph], float)
    # extend both ends by 12 px along end tangents
    a = seeds[0] + (seeds[0]-seeds[1])/np.linalg.norm(seeds[0]-seeds[1])*14
    b = seeds[-1] + (seeds[-1]-seeds[-2])/np.linalg.norm(seeds[-1]-seeds[-2])*14
    pts = np.vstack([a, seeds, b])
    xy, t, n, s = resample_polyline(pts, step=0.25, smooth=len(pts)*1.0)
    S, off = straighten(im, xy, n, half=32, dn=0.25)
    np.savez(OUT+f'p{ph}_straight1.npz', xy=xy, t=t, n=n, s=s, off=off, S=S)
    # S is (along, across, 3) at 4x both ways. Show with along-strip horizontal.
    vis = np.clip(S,0,255).astype(np.uint8).transpose(1,0,2)
    W = whiteness(S).T
    L = lab(S)
    stack = [vis]
    w8 = np.clip((W-80)/(255-80),0,1)*255
    stack.append(cv2.cvtColor(w8.astype(np.uint8), cv2.COLOR_GRAY2BGR))
    # high-contrast top range of luminance
    g = S.mean(axis=2).T
    g8 = np.clip((g-170)/(255-170),0,1)*255
    stack.append(cv2.cvtColor(g8.astype(np.uint8), cv2.COLOR_GRAY2BGR))
    # yellow-ness (R+G)/2 - B
    yb = (0.5*(S[...,2]+S[...,1])-S[...,0]).T
    y8 = np.clip((yb+5)/40,0,1)*255
    stack.append(cv2.cvtColor(y8.astype(np.uint8), cv2.COLOR_GRAY2BGR))
    out = np.vstack(stack)
    # tick marks every 20 px of arc
    for sv in range(0, int(s[-1]), 20):
        x = int(sv/0.25)
        cv2.line(out, (x,0), (x,10), (0,255,255), 1)
        cv2.putText(out, str(sv), (x+2,22), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0,255,255), 1)
    cv2.imwrite(OUT+f'p{ph}_straight1.png', out)
    print(ph, S.shape, s[-1])
