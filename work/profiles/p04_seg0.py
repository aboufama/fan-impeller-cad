import cv2, numpy as np
P='/home/user/fan-cad/photos/'; O='/home/user/fan-cad/work/profiles/'
for name,(x0,y0,x1,y1) in {'04':(300,580,640,900),'03':(200,460,500,720)}.items():
    im=cv2.imread(P+name+'.png')
    lab=cv2.cvtColor(im,cv2.COLOR_BGR2LAB).astype(np.float32)
    L=lab[...,0]*100/255; a=lab[...,1]-128; b=lab[...,2]-128
    C=np.hypot(a,b)
    c=np.s_[y0:y1,x0:x1]
    print(name,'L range',L[c].min(),L[c].max(),'C',C[c].min(),C[c].max())
    def sv(arr,fn,lo,hi):
        z=np.clip((arr[c]-lo)/(hi-lo),0,1)*255
        z=cv2.resize(z.astype(np.uint8),None,fx=4,fy=4,interpolation=cv2.INTER_NEAREST)
        cv2.imwrite(O+fn,z)
    sv(L,f'p{name}_L.png',20,100)
    sv(C,f'p{name}_C.png',0,45)
    sv(b,f'p{name}_b.png',-5,40)
