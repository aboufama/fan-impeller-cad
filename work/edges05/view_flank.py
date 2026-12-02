from lib import *
img,lab=load(); L=lab[...,0]
def pan(u0,v0,u1,v1,s,mode):
    if mode=='g':
        c=img[v0:v1,u0:u1].astype(np.float32)/255; c=(255*c**1.7).clip(0,255).astype(np.uint8)
        c=cv2.resize(c,None,fx=s,fy=s,interpolation=cv2.INTER_LANCZOS4)
    elif mode=='n':
        d=(L-cv2.GaussianBlur(L,(0,0),3.0))[v0:v1,u0:u1]; g=(127.5+127.5*d/3.0).clip(0,255).astype(np.uint8)
        c=cv2.cvtColor(cv2.resize(g,None,fx=s,fy=s,interpolation=cv2.INTER_CUBIC),cv2.COLOR_GRAY2BGR)
    else:   # stretched L 50..70
        d=L[v0:v1,u0:u1]; g=(255*(d-48)/(70-48)).clip(0,255).astype(np.uint8)
        c=cv2.cvtColor(cv2.resize(g,None,fx=s,fy=s,interpolation=cv2.INTER_CUBIC),cv2.COLOR_GRAY2BGR)
    ticks(c,u0,v0,u1,v1,s,step=5)
    return c
s=11
row=[]
for (u0,v0,u1,v1) in [(628,442,662,508),(618,500,658,566)]:
    for m in 'gsn':
        row.append(pan(u0,v0,u1,v1,s,m)); row.append(np.full((row[-1].shape[0],6,3),255,np.uint8))
h=max(r.shape[0] for r in row)
row=[np.pad(r,((0,h-r.shape[0]),(0,0),(0,0))) for r in row]
cv2.imwrite('z_flank.png',np.hstack(row)); print(np.hstack(row).shape)
