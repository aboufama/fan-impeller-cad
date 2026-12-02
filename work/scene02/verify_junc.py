import json, numpy as np, cv2, sys
from verify_lib import *
from verify_zoom import enh
im=photo()
src=sys.argv[1] if len(sys.argv)>1 else 'contour_fan.json'; tag=sys.argv[2] if len(sys.argv)>2 else 'j'
c=np.array(json.load(open(D+src))['points'])
b=json.load(open(D+'blades.json'))
S=12; tiles=[]
for bl in b['blades']:
    if bl['removed']: continue
    for key in ('junction_first','junction_last'):
        j=bl[key]; u,v=j['u'],j['v']
        x0=int(u-22); y0=int(v-22)
        raw,(x0,y0)=crop_up(im,x0,y0,x0+44,y0+44,S)
        e=enh(raw); ov=e.copy()
        poly(ov,c,x0,y0,S,(0,0,255),True,1)
        p=to_up([u,v],x0,y0,S); cv2.circle(ov,(int(p[0]),int(p[1])),6,(0,255,0),1,cv2.LINE_AA)
        cv2.putText(ov,f'b{bl["index"]} {key} ({u:.1f},{v:.1f})',(5,15),cv2.FONT_HERSHEY_SIMPLEX,0.45,(255,0,255),1,cv2.LINE_AA)
        for canvas in (e,ov):
            for gx in range((x0//5+1)*5,x0+44,5):
                pp=int((gx-x0+0.5)*S-0.5); cv2.line(canvas,(pp,canvas.shape[0]-8),(pp,canvas.shape[0]),(0,255,255),1)
                cv2.putText(canvas,str(gx),(pp+2,canvas.shape[0]-10),cv2.FONT_HERSHEY_SIMPLEX,0.35,(0,255,255),1,cv2.LINE_AA)
            for gy in range((y0//5+1)*5,y0+44,5):
                pp=int((gy-y0+0.5)*S-0.5); cv2.line(canvas,(canvas.shape[1]-8,pp),(canvas.shape[1],pp),(0,255,255),1)
                cv2.putText(canvas,str(gy),(canvas.shape[1]-30,pp+4),cv2.FONT_HERSHEY_SIMPLEX,0.35,(0,255,255),1,cv2.LINE_AA)
        tiles.append(np.hstack([e,np.full((e.shape[0],4,3),255,np.uint8),ov]))
for k in range(0,len(tiles),2):
    cv2.imwrite(D+f'verify_tiles/{tag}_{k//2}.png',np.vstack(tiles[k:k+2]))
print(len(tiles))
