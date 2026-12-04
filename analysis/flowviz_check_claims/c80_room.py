"""Claim 6: 'Stand in the room' turns the relative paths with the wheel.  Outside the rotating zone the simulated flow is fixed in the room,
so the turned path is right only as far as the flow there is the same all around the circle.  Measure: at stored line points outside the
zone, the spread of the room velocity (cylindrical components) around the circle through the point, relative to its mean magnitude."""
import numpy as np, json, base64, vtk, mylib as L
vtk.vtkObject.GlobalWarningDisplayOff()
rec=json.load(open('../flowviz/web/flowdata.json')); meta=rec[0]; lines=[r for r in rec if r['type']=='line']
dec=lambda s,dt:np.frombuffer(base64.b64decode(s),dtype=dt)
P=np.concatenate([dec(l['pos'],'<i2').reshape(-1,3)*meta['unit_mm']*1e-3 for l in lines]); win=np.concatenate([np.r_[np.zeros(l['win'][0],bool),np.ones(l['win'][1]-l['win'][0]+1,bool),np.zeros(l['n']-l['win'][1]-1,bool)] for l in lines])
ws=np.concatenate([dec(l['w'],'u1') for l in lines])
print('points',len(P),' in the window shown when riding with the wheel',win.sum(),'; of the window points clipped at 18 m/s (byte 255): %d = %.1f %%'%((ws[win]==255).sum(),100*(ws[win]==255).mean()))
zone=L.in_mrf(P); r=np.hypot(P[:,0],P[:,1]); z=P[:,2]
reg=np.where(zone,'zone',np.where(z>=L.MRF_Z1,'inlet side (z>3 mm)',np.where(z<=L.MRF_Z0,'outlet side (z<-38 mm)','beside the zone (r>110 mm)')))
for k in ('zone','inlet side (z>3 mm)','outlet side (z<-38 mm)','beside the zone (r>110 mm)'): print(f"  {k:28s}: {100*(reg==k).mean():5.1f} % of the stored points")
rng=np.random.default_rng(3); nth=36; th=np.arange(nth)/nth*2*np.pi
print('\nspread around the circle of the room velocity at line points outside the zone (std of the vector in cylindrical components / mean speed on the circle)')
for k in ('inlet side (z>3 mm)','outlet side (z<-38 mm)','beside the zone (r>110 mm)'):
    idx=np.where(reg==k)[0]; idx=rng.choice(idx,min(1200,len(idx)),replace=False)
    X=np.c_[(r[idx,None]*np.cos(th)).ravel(),(r[idx,None]*np.sin(th)).ravel(),np.repeat(z[idx],nth)]
    s=L.sample(X); ur,ut,uz=L.cyl(X,s['Up'].astype(float)); v=s['valid'].reshape(-1,nth)
    C=np.stack([ur,ut,uz],-1).reshape(-1,nth,3); C[~v]=np.nan
    mean=np.nanmean(C,axis=1); dev=np.sqrt(np.nansum(np.nanvar(C,axis=1),axis=1)); spd=np.nanmean(np.linalg.norm(C,axis=2),axis=1)
    rel=dev/np.maximum(spd,1e-6)
    print(f"  {k:28s}: median {100*np.median(rel):5.1f} %, 90th percentile {100*np.percentile(rel,90):5.1f} %, max {100*rel.max():5.1f} %  (speed there median {np.median(spd):.2f} m/s)")
    if k.startswith('outlet'):
        for lo,hi in ((-0.045,-0.038),(-0.060,-0.045),(-0.090,-0.060),(-0.130,-0.090)):
            m=(z[idx]>=lo)&(z[idx]<hi)
            if m.sum()>10: print(f"       z {lo*1e3:.0f}..{hi*1e3:.0f} mm: median {100*np.median(rel[m]):5.1f} %, 90th {100*np.percentile(rel[m],90):5.1f} %")
print('\nslow motion: %.1f steps per second x %.2f ms per step = %.2f ms of real time per second -> %.0f times slower; wheel angle per step %.4f rad = %.3f deg; %.2f deg per second = %.3f rev/min shown (real 1250)'%(25,meta['dt_ms'],25*meta['dt_ms'],1000/(25*meta['dt_ms']),meta['omega']*meta['dt_ms']/1000,np.degrees(meta['omega']*meta['dt_ms']/1000),25*np.degrees(meta['omega']*meta['dt_ms']/1000),25*np.degrees(meta['omega']*meta['dt_ms']/1000)/6))
print('omega = %.6f rad/s = %.3f rev/min'%(meta['omega'],meta['omega']*60/2/np.pi))
