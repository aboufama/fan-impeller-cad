# Tile the whole fan contour into zoomed crops: left = raw, right = contour drawn (thin).
import sys, json, numpy as np, cv2
from verify_lib import *
src = sys.argv[1] if len(sys.argv)>1 else 'contour_fan.json'
tag = sys.argv[2] if len(sys.argv)>2 else 'orig'
S=6
im=photo()
c=np.array(json.load(open(D+src))['points'])
ign=cv2.imread(D+'mask_ignore.png',0)
n=len(c); ntile=26
step=n/ntile
for k in range(ntile):
    seg=c[int(k*step):int((k+1)*step)+1]
    cx,cy=seg.mean(0); half=62
    x0=int(cx-half); y0=int(cy-half); x1=x0+2*half; y1=y0+2*half
    raw,(x0,y0)=crop_up(im,x0,y0,x1,y1,S)
    ov=raw.copy()
    poly(ov,c,x0,y0,S,(0,0,255),True,1)
    # index ticks every 20 contour points
    for i in range(0,n,20):
        p=to_up(c[i],x0,y0,S)
        if 0<=p[0]<ov.shape[1] and 0<=p[1]<ov.shape[0]:
            cv2.circle(ov,(int(p[0]),int(p[1])),3,(255,0,0),-1)
            if i%100==0: cv2.putText(ov,str(i),(int(p[0])+5,int(p[1])-5),cv2.FONT_HERSHEY_SIMPLEX,0.5,(255,0,0),1,cv2.LINE_AA)
    out=np.hstack([raw,np.full((raw.shape[0],6,3),255,np.uint8),ov])
    cv2.putText(out,f'tile {k} x0={x0} y0={y0} S={S}',(8,18),cv2.FONT_HERSHEY_SIMPLEX,0.5,(0,255,255),1,cv2.LINE_AA)
    cv2.imwrite(D+f'verify_tiles/{tag}_{k:02d}.png',out)
print('ok',n)
