import cv2, numpy as np
FR='/home/user/fan-cad/video/frames/f%04d.png'
for i in [1,75,113,230,310,489,590]:
    im=cv2.imread(FR%i)
    hsv=cv2.cvtColor(im,cv2.COLOR_BGR2HSV).astype(float)
    lab=cv2.cvtColor(im,cv2.COLOR_BGR2LAB).astype(float)
    S=hsv[...,1]; V=hsv[...,2]
    # print histogram of S for V>150
    print(i)
    for name,m in [('S<50&V>170',(S<50)&(V>170)),('S>70',(S>70))]:
        print('  ',name,m.mean().round(3),'lab mean',lab[m].mean(0).round(1),'std',lab[m].std(0).round(1), 'H',np.median(hsv[...,0][m]),'S',np.median(S[m]),'V',np.median(V[m]))
    h,_=np.histogram(S,bins=np.arange(0,260,10)); print('  S hist',h)
    h,_=np.histogram(lab[...,2],bins=np.arange(100,180,5)); print('  b hist',h)
