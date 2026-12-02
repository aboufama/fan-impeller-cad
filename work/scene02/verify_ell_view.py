import json, numpy as np, cv2, pickle
from verify_lib import *
from verify_ell import *
from verify_zoom import enh
hub=json.load(open(D+'hub.json')); F={f['name']:f for f in hub['features']}
out=pickle.load(open(D+'verify_ell_out.pkl','rb'))
im=photo()
def view(name,x0,y0,x1,y1,S,items,clahe=True):
    raw,(x0,y0)=crop_up(im,x0,y0,x1,y1,S)
    if clahe:
        lab=cv2.cvtColor(raw,cv2.COLOR_BGR2Lab); lab[...,0]=cv2.createCLAHE(clipLimit=3.0,tileGridSize=(4,4)).apply(lab[...,0]); base=cv2.cvtColor(lab,cv2.COLOR_Lab2BGR)
    else: base=raw
    ov=base.copy()
    for kind,obj,col in items:
        if kind=='ell': poly(ov,ell_pts(obj,1440),x0,y0,S,col,True,1)
        elif kind=='pts': dots(ov,obj,x0,y0,S,col,r=1.2)
        elif kind=='line': poly(ov,obj,x0,y0,S,col,False,1)
    for canvas in (base,ov):
        for gx in range((x0//10+1)*10,x1,10):
            p=int((gx-x0+0.5)*S-0.5); cv2.line(canvas,(p,0),(p,6),(0,0,255),1); cv2.putText(canvas,str(gx),(p+2,14),cv2.FONT_HERSHEY_SIMPLEX,0.35,(0,0,255),1,cv2.LINE_AA)
        for gy in range((y0//10+1)*10,y1,10):
            p=int((gy-y0+0.5)*S-0.5); cv2.line(canvas,(0,p),(6,p),(0,0,255),1); cv2.putText(canvas,str(gy),(8,p+4),cv2.FONT_HERSHEY_SIMPLEX,0.35,(0,0,255),1,cv2.LINE_AA)
    cv2.imwrite(D+f'verify_tiles/{name}_base.png',base); cv2.imwrite(D+f'verify_tiles/{name}_ov.png',ov)
G=(0,200,0); R=(0,0,255); B=(255,80,0); Y=(0,220,220); M=(255,0,255)
e,p,inl=out['boss_top_edge']
view('boss',340,305,450,410,10,[('ell',F['boss_top_edge'],R),('ell',e,G),('pts',p,Y),('ell',F['boss_base'],B)])
e,p,inl=out['bore_all']
view('bore',372,332,414,370,24,[('ell',F['bore'],R),('pts',p,Y),('ell',F['bore_outer_ring'],M),('line',np.array(F['bore']['flat_chord']),B)])
e,p,inl=out['recess_top_edge_all']
view('recessNear',380,400,490,450,10,[('ell',F['recess_top_edge'],R),('ell',F['recess_floor_edge'],B),('pts',p,Y),('ell',out['recess_top_edge_far'][0],G)])
view('recessFar',300,265,420,330,10,[('ell',F['recess_top_edge'],R),('ell',F['recess_floor_edge'],B),('pts',p,Y),('ell',out['recess_top_edge_far'][0],G)])
# residuals vs phi (relative to the author's ellipses)
for nm,key in (('boss_top_edge','boss_top_edge'),('recess_top_edge','recess_top_edge_all')):
    e,p,inl=out[key]
    d,t=ell_dist(p,F[nm])
    phi=np.degrees(np.arctan2(p[:,1]-F[nm]['cy'],p[:,0]-F[nm]['cx']))%360
    print(nm,'residual of my edge points to AUTHOR ellipse by screen angle (30 deg bins): mean / n')
    for a in range(0,360,30):
        m=(phi>=a)&(phi<a+30)
        print(f'   {a:3d}-{a+30:3d}: {d[m].mean():+.2f} (n={m.sum()})' if m.sum() else f'   {a:3d}: none')
