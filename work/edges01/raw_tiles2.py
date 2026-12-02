import sys; sys.path.insert(0,'/home/user/fan-cad/work/edges01')
from common import *
img = load_img(); m = load_mask()
g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32)
vals = g[m>0]
print('gray percentiles in mask', np.percentile(vals,[0.5,2,5,25,50,75,95,99.5]))
lo,hi = 150., 250.
st = np.clip((img.astype(np.float32)-lo)/(hi-lo),0,1)
st = (255*st**1.3).astype(np.uint8)
np.save(OUT+'/raw/stretch.npy', st)
S=5
k=0
for v0 in (310,475,640,805):
    for u0 in (125,300,475,650):
        w,h=190,180
        if (m[v0:v0+h,u0:u0+w]>0).mean()>=0.02:
            c = crop_up(st,u0,v0,w,h,S)
            for uu in range((u0//10+1)*10, u0+w, 10):
                x=int((uu-u0+0.5)*S-0.5); cv2.line(c,(x,0),(x,6 if uu%50 else 14),(0,0,255),1)
                if uu%50==0: cv2.putText(c,str(uu),(x+2,24),cv2.FONT_HERSHEY_SIMPLEX,0.4,(0,0,255),1,cv2.LINE_AA)
            for vv in range((v0//10+1)*10, v0+h, 10):
                y=int((vv-v0+0.5)*S-0.5); cv2.line(c,(0,y),(6 if vv%50 else 14,y),(0,0,255),1)
                if vv%50==0: cv2.putText(c,str(vv),(16,y+4),cv2.FONT_HERSHEY_SIMPLEX,0.4,(0,0,255),1,cv2.LINE_AA)
            cv2.imwrite(OUT+'/raw/str_%02d.png'%k, c)
        k+=1
