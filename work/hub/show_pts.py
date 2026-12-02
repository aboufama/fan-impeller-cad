import cv2,numpy as np,sys
cv2.setNumThreads(1)
S=4
cfg={'01':('scene01',(330,450,640,760)),'02':('scene02',(255,225,545,525)),'05':('scene05',(335,305,675,655))}
cols=[(0,0,255),(0,160,0),(255,0,0),(0,140,255),(255,0,255),(160,160,0),(0,0,120),(120,0,120),(0,90,90),(90,90,255),(30,200,200),(200,30,100),(100,255,100),(50,50,50),(0,255,255),(255,255,0)]
for p,(sc,(u0,v0,u1,v1)) in cfg.items():
    im=cv2.imread(f'/home/user/fan-cad/photos/{p}.png')
    c=cv2.resize(im[v0:v1,u0:u1],None,fx=S,fy=S,interpolation=cv2.INTER_LANCZOS4)
    z=np.load(f'/home/user/fan-cad/work/{sc}/hub_edges.npz')
    y=20
    for i,k in enumerate(z.files):
        a=z[k]
        col=cols[i%len(cols)]
        for (u,v) in a:
            x=int(round((u-u0+0.5)*S-0.5)); yy=int(round((v-v0+0.5)*S-0.5))
            cv2.circle(c,(x,yy),1,col,-1)
        cv2.putText(c,f'{k} ({len(a)})',(5,y),cv2.FONT_HERSHEY_SIMPLEX,0.45,col,1,cv2.LINE_AA); y+=16
    cv2.imwrite(f'pts_{p}.png',c)
    print(p,c.shape)
