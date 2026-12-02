"""Independent scale audit: own pose (verify_fit3d), bench plane parallel to the hub top face at depth Hb (model units)
below it, strips' saw-band boundaries (author's traces, verified visually) back-projected by ray/plane intersection.
Assumptions: pinhole, pp at centre, bench || top face, strips flat on the bench, marker pitch 10 mm."""
from verify_fit3d import *
fits=json.load(open(D+'verify_fit3d.json')); s=json.load(open(D+'strips.json'))
def backproject(uv,R,t,f,zplane):
    # ray: Xc = lam*d ; fan coords X = R^T (Xc - t); need X_z = zplane
    d=np.c_[(uv[:,0]-PP[0])/f,(uv[:,1]-PP[1])/f,np.ones(len(uv))]
    Rt=R.T; a=d@Rt.T[:, 2] if False else d@R[:,2]; b=t@R[:,2]
    lam=(zplane+b)/a
    Xc=d*lam[:,None]; return (Xc-t)@R      # fan coords (N,3)
def band_geom(R,t,f,zb):
    keys=['12','23','34','45','56','67']; B={}
    for k in keys:
        b=s['bands'][k]; B[k]={n:backproject(np.array(b[n]),R,t,f,zb)[:,:2] for n in ('upper_boundary','lower_boundary','centre_polyline')}
    # strip i (2..6) lies between band (i-1,i) and band (i,i+1). measure perpendicular distances at common stations
    res={'white':[], 'uu':[], 'cc':[], 'band':[]}
    for i in range(2,7):
        ka='%d%d'%(i-1,i); kb='%d%d'%(i,i+1)
        up_a,lo_a,ce_a=B[ka]['upper_boundary'],B[ka]['lower_boundary'],B[ka]['centre_polyline']
        up_b,ce_b=B[kb]['upper_boundary'],B[kb]['centre_polyline']
        # direction of the lower band (line fit), normal
        m=up_b.mean(0); u_,s_,vt=np.linalg.svd(up_b-m); dvec=vt[0]; nvec=np.array([-dvec[1],dvec[0]])
        # stations: overlap of the two bands along dvec, central 80 %
        sa=(up_a-m)@dvec; sb=(up_b-m)@dvec; lo,hi=max(sa.min(),sb.min()),min(sa.max(),sb.max()); st=np.linspace(lo+0.1*(hi-lo),hi-0.1*(hi-lo),25)
        def at(poly,sv):
            sp=(poly-m)@dvec; o=np.argsort(sp); return np.interp(sv,sp[o],((poly-m)@nvec)[o])
        res['white'].append(np.mean(np.abs(at(up_b,st)-at(lo_a,st)))); res['uu'].append(np.mean(np.abs(at(up_b,st)-at(up_a,st))))
        res['cc'].append(np.mean(np.abs(at(ce_b,st)-at(ce_a,st)))); res['band'].append(np.mean(np.abs(at(lo_a,st)-at(up_a,st))))
    return {k:np.array(v) for k,v in res.items()}
rows=[]
for fr in ('0.7','1.0','1.4'):
    p=np.array(fits[fr]['p']); f=fits[fr]['f']; q=unpack(p); R=rot_from(q['ax'],q['ay']); t=q['t']
    for Hb_mm_guess in (26.0,31.0,36.0):       # top face height above the bench (wall 26 mm [scene01] + clearance 0/5/10 mm), ~1 unit ~ 1 mm
        Hb=Hb_mm_guess/0.97
        g=band_geom(R,t,f,-Hb)
        # author's baseline rule: plastic width = white + 0.25*band above; sum(2..6) = 45 mm (kerf 1.0)
        mm_per_unit_base=45.0/np.sum(g['white']+0.25*g['band'])
        mm_uu=50.0/np.sum(g['uu'])            # gap as laid == kerf
        mm_tight=45.0/np.sum(g['uu'])         # strips abut (no gap), kerf 1.0
        D_base=2*q['R_out']*mm_per_unit_base
        # image scale at the strips and at the hub top face
        rows.append((fr,Hb_mm_guess,mm_per_unit_base,D_base,2*q['R_out']*mm_uu,2*q['R_out']*mm_tight,np.sum(g['white']),np.sum(g['uu']),g['uu']*mm_per_unit_base))
        print('f=%sH H_top_above_bench~%2.0fmm: mm/unit baseline %.4f -> hub OD %.2f mm | pitch(upper-upper)=10mm: OD %.2f | abutting strips, kerf 1: OD %.2f | per-strip u-u pitch (mm, baseline scale): %s'%(fr,Hb_mm_guess,mm_per_unit_base,D_base,2*q['R_out']*mm_uu,2*q['R_out']*mm_tight,np.round(g['uu']*mm_per_unit_base,2)))
    # other dims at Hb=31 baseline
    g=band_geom(R,t,f,-31/0.97); k=45.0/np.sum(g['white']+0.25*g['band'])
    print('   dims (mm) at baseline: floor dia %.2f, recess top dia %.2f, step depth %.2f, boss base dia %.2f, boss top dia %.2f, boss height %.2f, boss top above face %.2f, bore dia %.2f, z_sil %.2f'%(2*RF*k,2*q['R_rt']*k,-q['z_f']*k,2*q['R_bb']*k,2*q['R_bt']*k,(q['z_bt']-q['z_f'])*k,q['z_bt']*k,2*q['R_bore']*k,q['z_sil']*k))
np.save(D+'verify_scale_rows.npy',np.array([(float(a),b,c,d,e,f_) for a,b,c,d,e,f_,_,_,_ in rows]))
