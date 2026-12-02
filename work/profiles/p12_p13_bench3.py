import cv2, numpy as np
cv2.setNumThreads(1)
P='/home/user/fan-cad/photos/'
def stretch(name,x0,y0,x1,y1,z,out,lo=None,hi=None,gamma=1.0):
    im=cv2.imread(P+name)
    c=im[y0:y1,x0:x1].astype(np.float32)
    g=cv2.cvtColor(c.astype(np.uint8),cv2.COLOR_BGR2GRAY).astype(np.float32)
    if lo is None: lo=np.percentile(g,55)
    if hi is None: hi=np.percentile(g,99.8)
    c=cv2.resize(c,None,fx=z,fy=z,interpolation=cv2.INTER_CUBIC)
    o=np.clip((c-lo)/(hi-lo),0,1)**gamma*255
    cv2.imwrite(out,o.astype(np.uint8)); print(out,o.shape,lo,hi)
stretch('12.png',700,510,910,740,5,'p12_pile_str.png',lo=150,hi=245,gamma=1.5)
stretch('13.png',740,560,950,800,5,'p13_pile_str.png',lo=150,hi=250,gamma=1.5)
