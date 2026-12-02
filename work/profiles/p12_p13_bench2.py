import cv2, numpy as np
cv2.setNumThreads(1)
P='/home/user/fan-cad/photos/'
def crop(name, x0,y0,x1,y1, z, out, usm=0):
    im=cv2.imread(P+name).astype(np.float32)
    c=im[y0:y1,x0:x1]
    c=cv2.resize(c,None,fx=z,fy=z,interpolation=cv2.INTER_LANCZOS4)
    if usm:
        b=cv2.GaussianBlur(c,(0,0),usm*z)
        c=c+1.5*(c-b)
    cv2.imwrite(out,np.clip(c,0,255).astype(np.uint8))
    print(out,c.shape)
crop('12.png',700,510,910,740,5,'p12_pile.png')
crop('12.png',700,510,910,740,5,'p12_pile_usm.png',usm=2.0)
crop('13.png',740,560,950,800,5,'p13_pile.png')
crop('13.png',740,560,950,800,5,'p13_pile_usm.png',usm=2.0)
