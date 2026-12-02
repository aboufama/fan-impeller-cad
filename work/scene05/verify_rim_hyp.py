from verify_fit3d import *
from verify_zoom import zoom
pts=load_points(); fits=json.load(open(D+'verify_fit3d.json'))
P=np.array(json.load(open(D+'contour_fan.json'))['points'])
arcs={'right_lower':P[1126:1174],'bottom':P[1362:1397],'scar_flank':P[1059:1102]}
for fr in ('0.7','1.0','1.4'):
    p=np.array(fits[fr]['p']); f=fits[fr]['f']; q=unpack(p); R=rot_from(q['ax'],q['ay'])
    print('f=%sH  R_out=%.2f'%(fr,q['R_out']))
    for zr in (-24,-27,-30,-33,-36,-40):
        for k in (1.0,1.03):
            e=circ_ellipse(R,q['t'],f,q['R_out']*k,zr)
            print('   z_rim %5.1f R_rim=%.2fxR_out: '%(zr,k)+' | '.join('%s %+.2f'%(nm,ell_dist(e,a).mean()) for nm,a in arcs.items()))
# overlay for f=1.0: rim hypotheses
p=np.array(fits['1.0']['p']); f=fits['1.0']['f']; q=unpack(p); R=rot_from(q['ax'],q['ay'])
polys=[]
for zr,col in ((-27,(0,255,255)),(-33,(255,255,0)),(-40,(255,0,255))):
    polys.append((ell_pts(circ_ellipse(R,q['t'],f,q['R_out'],zr)),col,True))
polys.append((ell_pts(circ_ellipse(R,q['t'],f,q['R_out'],0.0)),(0,0,255),True))
polys.append((ell_pts(circ_ellipse(R,q['t'],f,q['R_out'],q['z_sil'])),(0,128,255),True))
zoom(440,560,670,660,6,'z_rimhyp_bot',contf='contour_fan.json',clahe=True,polys=polys,grid=10)
zoom(590,420,670,600,6,'z_rimhyp_right',contf='contour_fan.json',clahe=True,polys=polys,grid=10)
