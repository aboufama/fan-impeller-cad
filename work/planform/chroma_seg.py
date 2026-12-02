# own segmentation of the strip set (union) and the loose blade with a shading-robust chroma criterion
import numpy as np, cv2
from skimage import measure
from scipy import ndimage as ndi
from data import *
ROI={'02':(80,750,570,1050),'05':(210,915,720,1230)}
def lab_f(I):
    lab=cv2.cvtColor(I.astype(np.float32)/255,cv2.COLOR_BGR2LAB); return lab[...,0],lab[...,1],lab[...,2]
def seg(ph,sigma=1.0,dbg=True):
    I=img(ph); x0,y0,x1,y1=ROI[ph]; c=I[y0:y1,x0:x1]
    L,a,b=lab_f(c)
    # bench colour model from pixels far from white stuff
    C=np.hypot(a,b)
    bench=(L<62)&(C>14); plastic=(L>70)&(C<9)
    mb=np.array([np.median(a[bench]),np.median(b[bench])]); mp=np.array([np.median(a[plastic]),np.median(b[plastic])])
    # projection of chroma on the bench-plastic axis, 0 = plastic, 1 = bench
    sat=C/np.maximum(L,8.0)
    sb=np.median(sat[bench]); sp=np.median(sat[plastic]); s=np.clip((sat-sp)/(sb-sp),-0.5,1.8)
    sg=cv2.GaussianBlur(s,(0,0),sigma)
    info=dict(sat_bench=float(sb),sat_plastic=float(sp),bench_ab=mb.tolist(),plastic_ab=mp.tolist(),bench_L=float(np.median(L[bench])),plastic_L=float(np.median(L[plastic])))
    return dict(I=c,L=L,a=a,b=b,s=s,sg=sg,x0=x0,y0=y0,info=info)
def contours(ph,level=0.5,sigma=1.0):
    r=seg(ph,sigma); cs=measure.find_contours(r['sg'],level)
    out=[]
    for c in cs:
        if len(c)<200: continue
        p=np.c_[c[:,1]+r['x0'],c[:,0]+r['y0']]
        if np.hypot(*(p[0]-p[-1]))>2: continue
        A,cen=poly_area_centroid(p)
        if abs(A)<8000: continue
        if A<0: p=p[::-1]
        out.append((abs(A),cen,p))
    out.sort(key=lambda t:t[1][0])     # left (strips) then right (loose blade)
    return out,r
if __name__=='__main__':
    for ph in ['02','05']:
        out,r=contours(ph); print(ph,r['info'],[(round(a),np.round(c,1).tolist(),len(p)) for a,c,p in out])
        np.save(f'own_strips_union_{ph}.npy',out[0][2]); np.save(f'own_loose_{ph}.npy',out[1][2])
        # chroma-score image for inspection
        k=4; x0,y0,x1,y1=ROI[ph]
        sc=np.clip(r['sg']*255,0,255).astype(np.uint8); sc=cv2.resize(sc,None,fx=2,fy=2,interpolation=cv2.INTER_CUBIC)
        cv2.imwrite(f'dbg_chroma_{ph}.png',sc)
        L5=load_loose(ph)
        from strips_geom import strip_sides
        S,_=strip_sides(ph)
        for nm,(cx0,cy0,cx1,cy1) in {'stripsR':(ROI[ph][0]+150,ROI[ph][1]+20,ROI[ph][0]+260,ROI[ph][3]-10),'stripsL':(ROI[ph][0]+10,ROI[ph][1]+10,ROI[ph][0]+120,ROI[ph][3]-10)}.items():
            can=crop_up(img(ph),cx0,cy0,cx1,cy1,6)
            for s_,d in S.items(): draw_poly(can,d['contour'],cx0,cy0,6,(0,0,255),True,1)
            draw_poly(can,out[0][2],cx0,cy0,6,(0,255,0),True,1)
            cv2.imwrite(f'dbg_own_{nm}_{ph}.png',can)
