import cv2, numpy as np
im=cv2.imread('/home/user/fan-cad/photos/02.png')
L=np.load('feat_L.npy'); C=np.load('feat_C.npy'); R=C/np.maximum(L,5)
def show(name,x0,y0,x1,y1,s=4):
    for nm,arr,k in (('L',L,2.55),('C',C,8),('R',R,500)):
        c=np.clip(arr[y0:y1,x0:x1]*k,0,255).astype(np.uint8)
        c=cv2.resize(c,None,fx=s,fy=s,interpolation=cv2.INTER_NEAREST)
        cv2.imwrite(f'dbg_{name}_{nm}.png',c)
show('topgap',380,180,520,300,6)
# print table of L and C over grid in the gap region
np.set_printoptions(linewidth=250)
print('L'); print(L[200:290:6,390:510:6].astype(int))
print('C'); print(C[200:290:6,390:510:6].astype(int))
