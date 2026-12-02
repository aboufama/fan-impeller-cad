from verify_edge import *
import sys
def enh_crop(u0,v0,u1,v1,S,name,contf='contour_fan.json',maskf=None,extra=None, draw=True):
    im=img()
    lab=cv2.cvtColor(im,cv2.COLOR_BGR2LAB).astype(np.float32)
    c=im[v0:v1,u0:u1].astype(np.float32)
    # luminance stretch
    lo,hi=np.percentile(c,1),np.percentile(c,99)
    e=np.clip((c-lo)/(hi-lo),0,1)**0.8*255
    e=cv2.resize(e.astype(np.uint8),None,fx=S,fy=S,interpolation=cv2.INTER_LANCZOS4)
    # chroma map: sqrt((a-128)^2+(b-128)^2) -> gray
    ch=np.hypot(lab[v0:v1,u0:u1,1]-128,lab[v0:v1,u0:u1,2]-128)
    chv=np.clip(ch/ max(np.percentile(ch,99),1),0,1)*255
    chc=cv2.applyColorMap(cv2.resize(chv.astype(np.uint8),None,fx=S,fy=S,interpolation=cv2.INTER_CUBIC),cv2.COLORMAP_VIRIDIS)
    raw=e.copy()
    P=np.array(json.load(open(D+contf))['points'])
    outs=[raw]
    if draw:
        o=e.copy(); draw_poly(o,np.vstack([P,P[:1]]),u0,v0,S,(0,255,0),False,1)
        if maskf is not None:
            m=cv2.imread(D+maskf,0)
            for b in mask_boundary(m): draw_poly(o,b,u0,v0,S,(0,0,255),False,1)
        if extra is not None:
            for pts,col in extra: draw_pts(o,pts,u0,v0,S,col,2)
        outs.append(o)
    o2=chc.copy(); draw_poly(o2,np.vstack([P,P[:1]]),u0,v0,S,(255,255,255),False,1)
    outs.append(o2)
    # grid labels every 10 px
    for o in outs:
        for u in range((u0//10+1)*10,u1,10):
            x=int((u-u0+0.5)*S); cv2.line(o,(x,0),(x,6),(0,255,255),1); cv2.putText(o,str(u),(x+2,14),cv2.FONT_HERSHEY_SIMPLEX,0.35,(0,255,255),1)
        for v in range((v0//10+1)*10,v1,10):
            y=int((v-v0+0.5)*S); cv2.line(o,(0,y),(6,y),(0,255,255),1); cv2.putText(o,str(v),(8,y+4),cv2.FONT_HERSHEY_SIMPLEX,0.35,(0,255,255),1)
    for i,o in enumerate(outs): cv2.imwrite(D+'verify_tiles/%s_%d.png'%(name,i),o)
if __name__=='__main__':
    enh_crop(440,592,560,662,9,'enh_bottom')
    enh_crop(612,430,672,580,7,'enh_right')
