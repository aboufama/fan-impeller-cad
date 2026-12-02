import cv2, numpy as np, sys
# usage: tiles.py contour.npy prefix scale [u0 v0 u1 v1 ...]  draws contour over enhanced crops
from lib import *
im=cv2.imread(PHOTO)
def draw(conts,box,s,out,colors=((0,0,255),(0,200,0),(255,0,0)),closed=True,lo=30,hi=245,dots=False):
    u0,v0,u1,v1=box
    c=im[v0:v1,u0:u1].astype(np.float32)
    c=np.clip((c-lo)/(hi-lo),0,1)*255
    c=cv2.resize(c.astype(np.uint8),None,fx=s,fy=s,interpolation=cv2.INTER_CUBIC)
    for i,P in enumerate(conts):
        if P is None or len(P)==0: continue
        Q=((np.asarray(P,float)-[u0,v0]+0.5)*s).astype(np.int32)  # pixel centre -> crop coords
        if dots:
            for q in Q: cv2.circle(c,tuple(int(x) for x in q),1,colors[i%len(colors)],-1)
        else:
            cv2.polylines(c,[Q.reshape(-1,1,2)],closed,colors[i%len(colors)],1,cv2.LINE_AA)
    for u in range((u0//10+1)*10,u1,10):
        x=int((u-u0+0.5)*s); cv2.line(c,(x,0),(x,6 if u%50 else 14),(0,255,255),1)
        if u%50==0: cv2.putText(c,str(u),(x+2,24),cv2.FONT_HERSHEY_SIMPLEX,0.4,(0,255,255),1)
    for v in range((v0//10+1)*10,v1,10):
        y=int((v-v0+0.5)*s); cv2.line(c,(0,y),(6 if v%50 else 14,y),(0,255,255),1)
        if v%50==0: cv2.putText(c,str(v),(16,y+4),cv2.FONT_HERSHEY_SIMPLEX,0.4,(0,255,255),1)
    cv2.imwrite(out,c)
if __name__=='__main__':
    P=np.load(sys.argv[1]); pre=sys.argv[2]; s=float(sys.argv[3])
    a=list(map(int,sys.argv[4:]))
    for k in range(0,len(a),4):
        box=a[k:k+4]
        draw([P],box,s,f'{pre}_{box[0]}_{box[1]}.png')
