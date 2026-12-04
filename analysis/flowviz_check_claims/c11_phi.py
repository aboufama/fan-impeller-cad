"""Claim 1 with the solver's own face fluxes (phi): the cells are divided into those above and below a level z0; the faces
between the two sets inside the bore radius form a stair-step surface; phi through each face is conservative."""
import numpy as np, json, foamraw as R
OMEGA=130.899694; CFM=2118.88; RB=0.1143; RT=0.1054
procs=[R.read_proc(p) for p in range(4)]
print('cells', sum(len(P['cc']) for P in procs), 'internal faces', sum(P['nI'] for P in procs), 'zone cells', sum(P['inzone'].sum() for P in procs))
# inlet / outlet boundary flux
for nm in ('plenumPlus','plenumMinus'):
    q=sum(P['bphi'][nm].sum() for P in procs); print(nm,'boundary flux (out of the domain) m3/s',q,'=',q*CFM,'CFM')
def faces_for(z0):
    """returns arrays: flux toward +Z (absolute), face centre radius, |Sf_z|/|Sf| for all faces of the stair-step surface"""
    out=[]
    for ip,P in enumerate(procs):
        o=P['own'][:P['nI']]; n=P['nei']; zo=P['cc'][o,2]; zn=P['cc'][n,2]
        m=(zo<z0)!=(zn<z0); f=np.where(m)[0]
        rel=P['inzone'][o[f]]|P['inzone'][n[f]]
        rot=OMEGA*(-P['fc'][f,1]*P['Sf'][f,0]+P['fc'][f,0]*P['Sf'][f,1])      # (omega x r).Sf
        phi=P['phi'][f]+np.where(rel,rot,0.0)
        up=np.where(zn[f]>zo[f],phi,-phi)
        out.append((up,np.hypot(P['fc'][f,0],P['fc'][f,1]),np.abs(P['Sf'][f,2])/np.linalg.norm(P['Sf'][f],axis=1),P['fc'][f,2]))
        for pa in P['patches']:
            if pa['type']!='processor' or pa['nbr']<ip: continue
            Q=procs[pa['nbr']]; qa=[x for x in Q['patches'] if x['type']=='processor' and x['nbr']==ip][0]
            fo=np.arange(pa['start'],pa['start']+pa['n']); fn=np.arange(qa['start'],qa['start']+qa['n'])
            zo=P['cc'][P['own'][fo],2]; zn=Q['cc'][Q['own'][fn],2]; m=(zo<z0)!=(zn<z0)
            rel=P['inzone'][P['own'][fo]]|Q['inzone'][Q['own'][fn]]
            rot=OMEGA*(-P['fc'][fo,1]*P['Sf'][fo,0]+P['fc'][fo,0]*P['Sf'][fo,1])
            phi=P['bphi'][pa['name']]+np.where(rel,rot,0.0); up=np.where(zn>zo,phi,-phi)
            out.append((up[m],np.hypot(P['fc'][fo[m],0],P['fc'][fo[m],1]),np.abs(P['Sf'][fo[m],2])/np.linalg.norm(P['Sf'][fo[m]],axis=1),P['fc'][fo[m],2]))
    return [np.concatenate([x[k] for x in out]) for k in range(4)]
res=[]
print('\n z0 mm | down   back    net  (CFM, r<114.3) | faces  mean|nz| | back: inside tip r<105.4 / gap / hub wake r<40 | down r<95.4')
for zmm in [4,2,0,-10,-18,-30,-35,-36,-37,-38,-39,-39.5,-40,-41,-42,-43,-44,-45,-50,-60]:
    up,r,nz,zf=faces_for(zmm*1e-3); m=r<RB; q=up[m]; rr=r[m]
    back=q[q>0].sum()*CFM; down=-q[q<0].sum()*CFM
    b_tip=q[(q>0)&(rr<RT)&(rr>=0.040)].sum()*CFM; b_gap=q[(q>0)&(rr>=RT)].sum()*CFM; b_hub=q[(q>0)&(rr<0.040)].sum()*CFM
    print(f"{zmm:6.1f} | {down:6.1f} {back:5.1f} {down-back:6.1f} | {m.sum():6d} {nz[m].mean():.3f} | {b_tip:5.1f} / {b_gap:5.1f} / {b_hub:4.1f} | {-q[(q<0)&(rr<0.0954)].sum()*CFM:6.1f}   zface {zf[m].mean()*1e3:.2f} mm")
    res.append(dict(z0_mm=zmm,down=round(float(down),2),back=round(float(back),2),net=round(float(down-back),2),back_inside_tip=round(float(b_tip),2),back_gap=round(float(b_gap),2),back_hub_wake=round(float(b_hub),2),zface_mm=round(float(zf[m].mean()*1e3),2)))
json.dump(res,open('c11_phi.json','w'),indent=1)
