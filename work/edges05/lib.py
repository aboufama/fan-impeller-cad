import os, json, cv2, numpy as np
cv2.setNumThreads(1)
PHOTO='/home/user/fan-cad/photos/05.png'
SCENE='/home/user/fan-cad/work/scene05/'
OUT='/home/user/fan-cad/work/edges05/'
def load():
    img=cv2.imread(PHOTO)
    lab=cv2.cvtColor(img.astype(np.float32)/255.0,cv2.COLOR_BGR2Lab)
    return img,lab
def mask_fan():
    m=cv2.imread(SCENE+'mask_fan.png',cv2.IMREAD_GRAYSCALE)
    return m>127
def lcn(L,s=6.0,eps=1.5):
    m=cv2.GaussianBlur(L,(0,0),s)
    v=cv2.GaussianBlur(L*L,(0,0),s)-m*m
    return (L-m)/np.sqrt(np.maximum(v,0)+eps**2)
def enh(img,u0,v0,u1,v1,s,clip=3.0,tile=8):
    lab=cv2.cvtColor(img,cv2.COLOR_BGR2LAB)
    c=lab[v0:v1,u0:u1].copy()
    cl=cv2.createCLAHE(clipLimit=clip,tileGridSize=(tile,tile))
    c[...,0]=cl.apply(c[...,0])
    c=cv2.cvtColor(c,cv2.COLOR_LAB2BGR)
    return cv2.resize(c,None,fx=s,fy=s,interpolation=cv2.INTER_LANCZOS4)
def ticks(c,u0,v0,u1,v1,s,step=10,col=(0,0,255)):
    for u in range((u0//step+1)*step,u1,step):
        x=int(round((u-u0+0.5)*s)); L=10 if u%50==0 else 5
        cv2.line(c,(x,0),(x,L),col,1)
        if u%50==0 or step<10: cv2.putText(c,str(u),(x+2,20),cv2.FONT_HERSHEY_SIMPLEX,0.4,col,1)
    for v in range((v0//step+1)*step,v1,step):
        y=int(round((v-v0+0.5)*s)); L=10 if v%50==0 else 5
        cv2.line(c,(0,y),(L,y),col,1)
        if v%50==0 or step<10: cv2.putText(c,str(v),(12,y+4),cv2.FONT_HERSHEY_SIMPLEX,0.4,col,1)
    return c
def atomic_json(path,obj):
    tmp=path+'.tmp%d'%os.getpid()
    with open(tmp,'w') as f: json.dump(obj,f)
    os.replace(tmp,path)
def atomic_png(path,arr):
    tmp=path+'.tmp%d.png'%os.getpid()
    cv2.imwrite(tmp,arr); os.replace(tmp,path)
