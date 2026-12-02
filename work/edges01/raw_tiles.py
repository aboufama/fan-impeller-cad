import sys; sys.path.insert(0,'/home/user/fan-cad/work/edges01')
from common import *
img = load_img(); m = load_mask()
TILES=[]
k=0
for v0 in (310,475,640,805):
    for u0 in (125,300,475,650):
        TILES.append((k,u0,v0,190,180)); k+=1
S=5
os.makedirs(OUT+'/raw',exist_ok=True)
# local contrast enhanced version
lab = cv2.cvtColor(img, cv2.COLOR_BGR2Lab)
cl = cv2.createCLAHE(clipLimit=4.0, tileGridSize=(24,24))
lab2 = lab.copy(); lab2[...,0] = cl.apply(lab[...,0])
enh = cv2.cvtColor(lab2, cv2.COLOR_Lab2BGR)
cnts,_ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
for k,u0,v0,w,h in TILES:
    frac = (m[v0:v0+h,u0:u0+w]>0).mean()
    if frac<0.02: 
        print('skip',k,frac); continue
    for name,im in (('raw',img),('enh',enh)):
        c = crop_up(im,u0,v0,w,h,S)
        # ticks every 10 px with labels every 20
        for uu in range((u0//10+1)*10, u0+w, 10):
            x=int((uu-u0+0.5)*S-0.5); cv2.line(c,(x,0),(x,6 if uu%50 else 14),(0,0,255),1)
            if uu%50==0: cv2.putText(c,str(uu),(x+2,24),cv2.FONT_HERSHEY_SIMPLEX,0.4,(0,0,255),1,cv2.LINE_AA)
        for vv in range((v0//10+1)*10, v0+h, 10):
            y=int((vv-v0+0.5)*S-0.5); cv2.line(c,(0,y),(6 if vv%50 else 14,y),(0,0,255),1)
            if vv%50==0: cv2.putText(c,str(vv),(16,y+4),cv2.FONT_HERSHEY_SIMPLEX,0.4,(0,0,255),1,cv2.LINE_AA)
        cv2.imwrite(OUT+'/raw/%s_%02d.png'%(name,k), c)
    print(k,u0,v0,round(frac,2))
