import sys, numpy as np, cv2
sys.path.insert(0,'/home/user/fan-cad/work/profiles')
from p12_p13_lib import *
for ph in ['12','13']:
    d = np.load(OUT+f'p{ph}_straight1.npz')
    S, off, s = d['S'], d['off'], d['s']
    W = whiteness(S); L = lab(S)
    b = L[...,2]-128; a = L[...,1]-128
    mask = W>150
    def norm(x,lo,hi): return (np.clip((x-lo)/(hi-lo),0,1)*255).astype(np.uint8)
    bb = norm(b,-2,14) if ph=='12' else norm(b,-4,12)
    ww = norm(W,150,255)
    bb[~mask]=0
    rows=[]
    for img in [np.clip(S,0,255).astype(np.uint8), cv2.cvtColor(ww,cv2.COLOR_GRAY2BGR), cv2.applyColorMap(bb,cv2.COLORMAP_JET)]:
        v = img.transpose(1,0,2)[int((32-28)/0.25):int((32+28)/0.25)]   # off -28..28
        v = cv2.resize(v,None,fx=1.5,fy=1.5,interpolation=cv2.INTER_CUBIC)  # 6x
        rows.append(v)
    out=np.vstack(rows)
    for sv in range(0,int(s[-1]),10):
        x=int(sv*6); cv2.line(out,(x,0),(x,6 if sv%50 else 14),(0,255,255),1)
        if sv%50==0: cv2.putText(out,str(sv),(x+2,26),cv2.FONT_HERSHEY_SIMPLEX,0.5,(0,255,255),1)
    h=out.shape[0]//3
    for k in range(3):
        for o in range(-20,21,10):
            y=int(k*h+(o+28)*6); cv2.line(out,(0,y),(10,y),(0,255,255),1)
    half=out.shape[1]//2
    cv2.imwrite(OUT+f'p{ph}_maps_L.png', out[:, :half+60]); cv2.imwrite(OUT+f'p{ph}_maps_R.png', out[:, half-60:])
    print(out.shape)
