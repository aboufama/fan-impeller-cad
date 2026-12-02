import cv2, numpy as np
L=np.load('feat_L.npy'); C=np.load('feat_C.npy')
np.set_printoptions(linewidth=250)
def tab(x0,y0,x1,y1,st):
    print('region',x0,y0,x1,y1,'step',st)
    print('L'); print(L[y0:y1:st,x0:x1:st].astype(int))
    print('C'); print(C[y0:y1:st,x0:x1:st].astype(int))
tab(100,390,300,460,8)   # left blade lower edge + shadow
tab(380,440,560,540,8)   # hub lower right + stub
