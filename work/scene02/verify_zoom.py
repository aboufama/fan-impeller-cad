# zoomed, contrast-stretched crops of problem zones with the contour drawn thin
import sys, json, numpy as np, cv2
from verify_lib import *
def enh(crop, lo=None, hi=None):
    c=crop.astype(np.float32)
    if lo is None: lo=np.percentile(c,1)
    if hi is None: hi=np.percentile(c,99)
    return np.clip((c-lo)/(hi-lo)*255,0,255).astype(np.uint8)
def zoom(name, x0,y0,x1,y1,S, contours=(), lo=None,hi=None, extra=None, src=None):
    im=photo() if src is None else src
    raw,(x0,y0)=crop_up(im,x0,y0,x1,y1,S)
    e=enh(raw,lo,hi)
    ov=e.copy()
    for c,col in contours:
        poly(ov,c,x0,y0,S,col,True,1)
    if extra: extra(ov,x0,y0,S)
    # grid ticks every 10 px
    for canvas in (e,ov):
        for gx in range((x0//10+1)*10,x1,10):
            p=int((gx-x0+0.5)*S-0.5); cv2.line(canvas,(p,0),(p,6),(0,255,255),1)
            cv2.putText(canvas,str(gx),(p+2,16),cv2.FONT_HERSHEY_SIMPLEX,0.35,(0,255,255),1,cv2.LINE_AA)
        for gy in range((y0//10+1)*10,y1,10):
            p=int((gy-y0+0.5)*S-0.5); cv2.line(canvas,(0,p),(6,p),(0,255,255),1)
            cv2.putText(canvas,str(gy),(8,p+4),cv2.FONT_HERSHEY_SIMPLEX,0.35,(0,255,255),1,cv2.LINE_AA)
    out=np.hstack([e,np.full((e.shape[0],6,3),255,np.uint8),ov])
    cv2.imwrite(D+f'verify_tiles/{name}.png',out)
if __name__=='__main__':
    c=np.array(json.load(open(D+(sys.argv[1] if len(sys.argv)>1 else 'contour_fan.json')))['points'])
    tag=sys.argv[2] if len(sys.argv)>2 else 'z'
    R=(0,0,255)
    zoom(tag+'_wedge',505,300,595,372,8,[(c,R)])
    zoom(tag+'_rwall',480,355,545,460,8,[(c,R)])
    zoom(tag+'_sliver',400,430,520,535,7,[(c,R)])
    zoom(tag+'_rim',355,470,440,520,9,[(c,R)])
    zoom(tag+'_j4',290,440,335,490,12,[(c,R)])
    zoom(tag+'_lwall',270,395,330,480,9,[(c,R)])
