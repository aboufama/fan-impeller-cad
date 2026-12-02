import sys; sys.path.insert(0,'/home/user/fan-cad/work/edges01')
from common import *
img = load_img().astype(np.float32)
def rend(lo,hi,g=1.0):
    return (255*np.clip((img-lo)/(hi-lo),0,1)**g).astype(np.uint8)
A = rend(140,250,1.2); B = rend(195,256,1.0)
def zoom(name,u0,v0,w,h,s, polys=(), both=True, tick=10):
    outs=[]
    for im in ((A,B) if both else (A,)):
        c = crop_up(im,u0,v0,w,h,s)
        for uu in range((u0//tick+1)*tick, u0+w, tick):
            x=int((uu-u0+0.5)*s-0.5); big = uu%50==0
            cv2.line(c,(x,0),(x,12 if big else 5),(0,0,255),1)
            cv2.putText(c,str(uu),(x+2,22 if big else 14),cv2.FONT_HERSHEY_SIMPLEX,0.36,(0,0,255),1,cv2.LINE_AA)
        for vv in range((v0//tick+1)*tick, v0+h, tick):
            y=int((vv-v0+0.5)*s-0.5); big = vv%50==0
            cv2.line(c,(0,y),(12 if big else 5,y),(0,0,255),1)
            cv2.putText(c,str(vv),(14 if big else 7,y+4),cv2.FONT_HERSHEY_SIMPLEX,0.36,(0,0,255),1,cv2.LINE_AA)
        for pts,col in polys: draw_poly(c,pts,u0,v0,s,col,1)
        outs.append(c)
    cv2.imwrite(OUT+'/raw/z_%s.png'%name, np.hstack(outs))
if __name__=='__main__':
    R = dict(b4root=(340,640,100,100,7), b3rootR=(505,685,100,75,7), b2root=(560,605,100,125,6), b3rootL=(420,705,100,70,7),
             b4rim=(250,690,150,75,5), b5edge=(280,530,120,75,6), b0edge=(420,330,70,180,4), b1edge=(555,480,140,90,5), b2edge=(610,610,190,110,4))
    for k,v in R.items(): zoom(k,*v)
