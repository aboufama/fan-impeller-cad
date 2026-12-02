import cv2, numpy as np, sys
from lib import *
def tiles(conts,prefix,bbox,win=200,s=4,cols=None,img=None,closed=True,pts=None):
    im=load() if img is None else img
    x0,y0,x1,y1=bbox
    out=[]
    for ty in range(y0,y1,win):
        for tx_ in range(x0,x1,win):
            X1=min(tx_+win,im.shape[1]); Y1=min(ty+win,im.shape[0])
            # skip tiles without contour
            hit=False
            for c in conts:
                c=np.asarray(c)
                if ((c[:,0]>=tx_)&(c[:,0]<X1)&(c[:,1]>=ty)&(c[:,1]<Y1)).any(): hit=True
            if not hit: continue
            cv=up(im,tx_,ty,X1,Y1,s)
            for i,c in enumerate(conts):
                col=(0,0,255) if cols is None else cols[i]
                draw_poly(cv,c,tx_,ty,s,col,closed,1)
            if pts is not None:
                for p,col in pts: draw_pts(cv,[p],tx_,ty,s,col,3)
            cv2.putText(cv,f'{tx_},{ty}',(4,14),cv2.FONT_HERSHEY_SIMPLEX,0.45,(0,255,0),1)
            fn=f'{prefix}_{tx_}_{ty}.png'; cv2.imwrite(fn,cv); out.append(fn)
    return out
if __name__=='__main__':
    name=sys.argv[1]
    c2=np.load(f'cont_{name}_ref.npy')
    bb=[int(c2[:,0].min())-8,int(c2[:,1].min())-8,int(c2[:,0].max())+8,int(c2[:,1].max())+8]
    print(tiles([c2],f't_{name}',bb,win=int(sys.argv[2]) if len(sys.argv)>2 else 200))
