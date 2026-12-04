"""Claim 7: flowdata.json against lines.pkl and against the raw field (own probe)."""
import numpy as np, json, base64, pickle, vtk, mylib as L
vtk.vtkObject.GlobalWarningDisplayOff()
rec=json.load(open('../flowviz/web/flowdata.json')); meta=rec[0]; imp=rec[1]; lines=[r for r in rec if r['type']=='line']
D=pickle.load(open('../flowviz/work/lines.pkl','rb')); PL=D['lines']; DT=D['DT']
print('meta',{k:v for k,v in meta.items()})
print('lines in flowdata.json:',len(lines),' in lines.pkl:',len(PL),' kinds:',{k:sum(l['kind']==k for l in lines) for k in ('top','rim')},' total points',sum(l['n'] for l in lines))
dec=lambda s,dt:np.frombuffer(base64.b64decode(s),dtype=dt)
unit=meta['unit_mm']; WS=meta['w_scale']; US=meta['u_scale']
mx=dict(pos=0,w=0,u=0,back=0); clipw=clipu=0; npt=0; ovf=0; inzone=0; inwin=0; winzone=0
for l,p in zip(lines,PL):
    P=dec(l['pos'],'<i2').reshape(-1,3)*unit; w=dec(l['w'],'u1')/255*WS; u=dec(l['u'],'u1')/255*US; b=dec(l['back'],'u1')
    assert len(P)==l['n']==len(p['P'])
    Pm=p['P']*1e3; mx['pos']=max(mx['pos'],np.abs(P-Pm).max()); ovf+=(np.abs(Pm)>327.67).sum()
    ok=p['ws']<=WS; mx['w']=max(mx['w'],np.abs(w-p['ws'])[ok].max()); clipw+=(~ok).sum()
    ok=p['us']<=US; mx['u']=max(mx['u'],np.abs(u-p['us'])[ok].max()); clipu+=(~ok).sum()
    mx['back']+=int((b!=(p['uz']>0.3)).sum()); npt+=len(P)
    z=L.in_mrf(P*1e-3); inzone+=z.sum(); a0,a1=l['win']; inwin+=a1-a0+1; winzone+=z[a0:a1+1].sum()
print('all lines: largest position difference json - pkl: %.4f mm (unit 0.01 mm); coordinates beyond the int16 range: %d'%(mx['pos'],ovf))
print('           largest difference of the relative speed %.3f m/s (step %.3f), of the room speed %.3f m/s (step %.3f); back-flag mismatches: %d of %d points'%(mx['w'],WS/255,mx['u'],US/255,mx['back'],npt))
print('           points clipped at the top of the scale: relative speed > %g m/s: %d, room speed > %g m/s: %d (max in pkl: %.2f, %.2f)'%(WS,clipw,US,clipu,max(p['ws'].max() for p in PL),max(p['us'].max() for p in PL)))
print('           share of all stored points inside the rotating zone of the run (r<110, -38<z<3 mm): %.1f %%; of the points shown when riding with the wheel: %.1f %%'%(100*inzone/npt,100*winzone/inwin))
dur=np.array([l['n'] for l in lines])*DT*1e3; print('           duration of the lines (ms): min %.0f median %.0f max %.0f; dt = %.2f ms'%(dur.min(),np.median(dur),dur.max(),DT*1e3))
# five lines, ten points each, against the own probe
pick=[3, 60, 110, 170, 200]; rows=[]
print('\nfive lines x ten points against the own probe of grid.vtu (cell = value of the containing cell, pt = interpolated from mesh points)')
print(' line kind r_seed | point | x y z (mm) | rel. speed: json / own pt / own cell | room speed: json / own pt / own cell | back flag json / own uz pt (m/s) | step speed |dP|/dt vs own |W| at the mid-point, cos of the angle')
tot=dict(dw=[],du=[],dwc=[],duc=[],bk=0,n=0,ratio=[],cos=[])
for li in pick:
    l=lines[li]; P=dec(l['pos'],'<i2').reshape(-1,3)*unit; w=dec(l['w'],'u1')/255*WS; u=dec(l['u'],'u1')/255*US; b=dec(l['back'],'u1')
    a0,a1=l['win']; ii=np.unique(np.r_[np.linspace(a0,a1-1,7).astype(int), np.linspace(0,l['n']-2,5).astype(int)[[0,1,3]]])[:10]
    X=P[ii]*1e-3; s=L.sample(X); Xm=0.5*(P[ii]+P[ii+1])*1e-3; sm=L.sample(Xm)
    for k,i in enumerate(ii):
        Wp=s['Up'][k].astype(float).copy(); Wp[0]+=L.OMEGA*X[k,1]; Wp[1]-=L.OMEGA*X[k,0]
        Wc=s['Uc'][k].astype(float).copy(); Wc[0]+=L.OMEGA*X[k,1]; Wc[1]-=L.OMEGA*X[k,0]
        Wm=sm['Up'][k].astype(float).copy(); Wm[0]+=L.OMEGA*Xm[k,1]; Wm[1]-=L.OMEGA*Xm[k,0]
        dP=(P[i+1]-P[i])*1e-3/DT; ratio=np.linalg.norm(dP)/np.linalg.norm(Wm); cos=dP@Wm/np.linalg.norm(dP)/np.linalg.norm(Wm)
        wp,wc,up,uc=np.linalg.norm(Wp),np.linalg.norm(Wc),np.linalg.norm(s['Up'][k]),np.linalg.norm(s['Uc'][k])
        own_back=int(s['Up'][k,2]>0.3)
        print(f"  {li:3d} {l['kind']} {l['r']:5.1f} | {i:4d} | {P[i,0]:7.2f} {P[i,1]:7.2f} {P[i,2]:7.2f} | {w[i]:5.2f} / {wp:5.2f} / {wc:5.2f} | {u[i]:5.2f} / {up:5.2f} / {uc:5.2f} | {b[i]} / {s['Up'][k,2]:+5.2f} {'ok' if b[i]==own_back else 'DIFFERENT'} | {ratio:5.3f}  {cos:6.4f}")
        if s['valid'][k]:
            tot['dw'].append(w[i]-min(wp,WS)); tot['du'].append(u[i]-min(up,US)); tot['dwc'].append(w[i]-min(wc,WS)); tot['duc'].append(u[i]-min(uc,US)); tot['bk']+=int(b[i]!=own_back); tot['n']+=1; tot['ratio'].append(ratio); tot['cos'].append(cos)
for k in ('dw','du','dwc','duc','ratio','cos'): tot[k]=np.array(tot[k])
print('\n%d points: relative speed json - own (point-interp.): mean %+.3f, max abs %.3f m/s; json - own (cell value): mean %+.3f, max abs %.3f'%(tot['n'],tot['dw'].mean(),np.abs(tot['dw']).max(),tot['dwc'].mean(),np.abs(tot['dwc']).max()))
print('           room speed json - own (point-interp.): mean %+.3f, max abs %.3f m/s; json - own (cell value): mean %+.3f, max abs %.3f'%(tot['du'].mean(),np.abs(tot['du']).max(),tot['duc'].mean(),np.abs(tot['duc']).max()))
print('           back flag different from own: %d;  step length / (|W| dt): mean %.3f, min %.3f, max %.3f; cos: min %.4f'%(tot['bk'],tot['ratio'].mean(),tot['ratio'].min(),tot['ratio'].max(),tot['cos'].min()))
# all points of all lines: step speed against stored relative speed (pkl), as a check of "the marker moves at the right speed"
rat=[]
for p in PL:
    v=np.linalg.norm(np.diff(p['P'],axis=0),axis=1)/DT; ws=0.5*(p['ws'][1:]+p['ws'][:-1]); rat.append(v/np.maximum(ws,1e-6))
rat=np.concatenate(rat); print('all points: step length/dt divided by the stored relative speed: median %.4f, 1 %%..99 %%: %.3f..%.3f'%(np.median(rat),*np.percentile(rat,[1,99])))
# impeller surface pressure mapping: mean of the stored pressure byte on upward and downward looking blade vertices
V=dec(imp['pos'],'<i2').reshape(-1,3)*unit; Tt=dec(imp['idx'],'<u2' if imp['idx_bytes']==2 else '<u4').reshape(-1,3).astype(int); pv=dec(imp['p'],'i1')/127*meta['pressure_scale_Pa']
fn=np.cross(V[Tt[:,1]]-V[Tt[:,0]],V[Tt[:,2]]-V[Tt[:,0]]); vn=np.zeros_like(V)
for k in range(3): np.add.at(vn,Tt[:,k],fn)
vn/=np.maximum(np.linalg.norm(vn,axis=1,keepdims=True),1e-12); rv=np.hypot(V[:,0],V[:,1])
bl=(rv>45)&(rv<100)
print('impeller in the json: %d vertices, %d triangles, r max %.2f mm, z %.2f..%.2f mm'%(len(V),len(Tt),rv.max(),V[:,2].min(),V[:,2].max()))
print('   stored pressure on blade vertices (45<r<100 mm): looking toward +Z %.1f Pa, toward -Z %.1f Pa (patch values, area mean over the whole faces: -27.3 and -0.5 Pa); clipped at +-100 Pa: %.2f %% of vertices'%(pv[bl&(vn[:,2]>0.5)].mean(),pv[bl&(vn[:,2]<-0.5)].mean(),100*(np.abs(pv)>=99.9).mean()))
