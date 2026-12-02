import cv2, sys, numpy as np
# draw iso-L contours at given levels over an enhanced crop
u0,v0,u1,v1=map(int,sys.argv[1:5]); s=int(sys.argv[5]); out=sys.argv[6]; levels=[float(x) for x in sys.argv[7:]]
im=cv2.imread('/home/user/fan-cad/photos/05.png')
L=np.load('feat_L.npy')
c=im[v0:v1,u0:u1].astype(np.float32)
c=np.clip((c-30)/(240-30),0,1)*255
c=cv2.resize(c.astype(np.uint8),None,fx=s,fy=s,interpolation=cv2.INTER_CUBIC)
Ls=cv2.GaussianBlur(L,(0,0),0.7)[v0:v1,u0:u1]
Lz=cv2.resize(Ls,None,fx=s,fy=s,interpolation=cv2.INTER_CUBIC)
cols=[(0,0,255),(0,200,0),(255,0,0),(255,0,255),(0,200,255)]
for i,lv in enumerate(levels):
    m=(Lz>lv).astype(np.uint8)
    cn,_=cv2.findContours(m,cv2.RETR_LIST,cv2.CHAIN_APPROX_NONE)
    cv2.drawContours(c,cn,-1,cols[i%5],1)
for u in range((u0//10+1)*10,u1,10):
    x=int((u-u0)*s); cv2.line(c,(x,0),(x,6 if u%50 else 14),(0,255,255),1)
    if u%50==0: cv2.putText(c,str(u),(x+2,24),cv2.FONT_HERSHEY_SIMPLEX,0.4,(0,255,255),1)
for v in range((v0//10+1)*10,v1,10):
    y=int((v-v0)*s); cv2.line(c,(0,y),(6 if v%50 else 14,y),(0,255,255),1)
    if v%50==0: cv2.putText(c,str(v),(16,y+4),cv2.FONT_HERSHEY_SIMPLEX,0.4,(0,255,255),1)
cv2.imwrite(out,c)
