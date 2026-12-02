import numpy as np, cv2
from data import *
from chroma_seg import seg
from strips_geom import strip_sides
for ph,(x0,y0,x1,y1) in [('02',(288,868,336,926)),('05',(424,1038,472,1100))]:
    k=12; r=seg(ph,0.8); I=img(ph)
    raw=crop_up(I,x0,y0,x1,y1,k)
    sc=np.clip(r['s'][y0-r['y0']:y1-r['y0'],x0-r['x0']:x1-r['x0']]*200,0,255).astype(np.uint8)
    sc=cv2.cvtColor(cv2.resize(sc,None,fx=k,fy=k,interpolation=cv2.INTER_NEAREST),cv2.COLOR_GRAY2BGR)
    Lc=np.clip(r['L'][y0-r['y0']:y1-r['y0'],x0-r['x0']:x1-r['x0']]*2.55,0,255).astype(np.uint8)
    Lc=cv2.cvtColor(cv2.resize(Lc,None,fx=k,fy=k,interpolation=cv2.INTER_NEAREST),cv2.COLOR_GRAY2BGR)
    S,_=strip_sides(ph)
    for can in (raw,sc,Lc):
        for s_,d_ in S.items(): draw_poly(can,d_['contour'],x0,y0,k,(0,0,255),True,1)
        draw_poly(can,np.load(f'own_strips_union_{ph}.npy'),x0,y0,k,(0,255,0),True,1)
    cv2.imwrite(f'v_end4_{ph}.png',np.hstack([crop_up(I,x0,y0,x1,y1,k),raw,sc]))
    # numeric profile along a horizontal line through the middle of strip 4's right end
    v={'02':897,'05':1066}[ph]
    us=range(x0+4,x1-2)
    print(ph,'row',v); print('  u  ',' '.join('%4d'%u for u in us)); print('  L  ',' '.join('%4.0f'%r['L'][v-r['y0'],u-r['x0']] for u in us)); print('  sat',' '.join('%4.2f'%r['s'][v-r['y0'],u-r['x0']] for u in us))
