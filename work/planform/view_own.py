import numpy as np, cv2, sys
from data import *
from strips_geom import strip_sides
def tile(ph,box,k,name,which='strips'):
    x0,y0,x1,y1=box; can=crop_up(img(ph),x0,y0,x1,y1,k); raw=can.copy()
    if which=='strips':
        S,_=strip_sides(ph)
        for s_,d_ in S.items(): draw_poly(can,d_['contour'],x0,y0,k,(0,0,255),True,1)
        draw_poly(can,np.load(f'own_strips_union_{ph}.npy'),x0,y0,k,(0,255,0),True,1)
    else:
        draw_poly(can,load_loose(ph)['contour'],x0,y0,k,(0,0,255),True,1)
        draw_poly(can,np.load(f'own_loose_{ph}.npy'),x0,y0,k,(0,255,0),True,1)
    cv2.imwrite(name,np.hstack([raw,can]))
tile('02',(268,835,338,935),8,'v_02_R1.png'); tile('02',(225,925,300,1030),8,'v_02_R2.png')
tile('05',(400,1005,470,1105),8,'v_05_R1.png'); tile('05',(370,1095,450,1215),7,'v_05_R2.png')
tile('02',(100,790,170,890),8,'v_02_L1.png'); tile('02',(100,880,170,1000),7,'v_02_L2.png')
tile('05',(228,960,300,1060),8,'v_05_L1.png'); tile('05',(225,1050,300,1190),6,'v_05_L2.png')
