"""Minimal own reader of the binary OpenFOAM mesh and flux files of the run (label=32, scalar=64, little endian)."""
import numpy as np, re, os
RUN='../cfd/runs/ring_ccw_h077'
_num=re.compile(rb'\s*(\d+)\s*\(')
def _body(path):
    b=open(path,'rb').read(); i=b.find(b'// * * *'); return b, b.find(b'\n',i)
def _list(b,pos,dtype,ncomp=1):
    m=_num.match(b,pos); n=int(m.group(1)); s=m.end(); a=np.frombuffer(b,dtype=dtype,count=n*ncomp,offset=s)
    return (a.reshape(n,ncomp) if ncomp>1 else a), s+a.nbytes+1
def read_proc(p, time='500'):
    d=f'{RUN}/processor{p}'; pm=d+'/constant/polyMesh'
    b,pos=_body(pm+'/points'); pts,_=_list(b,pos,'<f8',3)
    b,pos=_body(pm+'/faces'); off,pos=_list(b,pos,'<i4'); lab,_=_list(b,pos,'<i4')
    b,pos=_body(pm+'/owner'); own,_=_list(b,pos,'<i4')
    b,pos=_body(pm+'/neighbour'); nei,_=_list(b,pos,'<i4')
    # boundary
    txt=open(pm+'/boundary','rb').read().decode('latin1'); patches=[]
    for m in re.finditer(r'(\w+)\s*\{([^}]*)\}',txt[txt.find('('):]):
        body=m.group(2); nf=re.search(r'nFaces\s+(\d+)',body); sf=re.search(r'startFace\s+(\d+)',body)
        if nf: patches.append(dict(name=m.group(1),n=int(nf.group(1)),start=int(sf.group(1)),type=re.search(r'type\s+(\w+)',body).group(1),
                                   nbr=int(re.search(r'neighbProcNo\s+(\d+)',body).group(1)) if 'neighbProcNo' in body else None))
    # cell zone
    b,pos=_body(pm+'/cellZones'); i=b.find(b'cellLabels'); i=b.find(b'List<label>',i)+len(b'List<label>'); zone,_=_list(b,i,'<i4')
    # phi
    b,pos=_body(f'{d}/{time}/phi'); i=b.find(b'internalField'); i=b.find(b'List<scalar>',i)+len(b'List<scalar>'); phi,pos=_list(b,i,'<f8')
    bphi={}
    for P in patches:
        i=b.find(('\n    '+P['name']+'\n').encode(),pos)
        j=b.find(b'value',i); k=b.find(b'List<scalar>',j)
        if P['n']==0: bphi[P['name']]=np.zeros(0); continue
        if b[j:k].find(b'nonuniform')<0 or k<0 or k-j>60:
            mm=re.compile(rb'value\s+uniform\s+([-\d.eE+]+)').match(b,j); bphi[P['name']]=np.full(P['n'],float(mm.group(1)) if mm else 0.0); continue
        bphi[P['name']],_=_list(b,k+len(b'List<scalar>'),'<f8')
    # U cell values
    b,pos=_body(f'{d}/{time}/U'); i=b.find(b'internalField'); i=b.find(b'List<vector>',i)+len(b'List<vector>'); Uc,_=_list(b,i,'<f8',3)
    nF=len(off)-1; nv=np.diff(off); fid=np.repeat(np.arange(nF),nv); M=len(lab)
    nxt=np.arange(M)+1; nxt[off[1:]-1]=off[:-1]
    P0=pts[lab]; P1=pts[lab[nxt]]
    ctr=np.stack([np.bincount(fid,weights=P0[:,k],minlength=nF)/nv for k in range(3)],1)
    a=0.5*np.cross(P0-ctr[fid],P1-ctr[fid]); Sf=np.stack([np.bincount(fid,weights=a[:,k],minlength=nF) for k in range(3)],1)
    nrm=Sf/np.maximum(np.linalg.norm(Sf,axis=1,keepdims=True),1e-300); w=(a*nrm[fid]).sum(1); tc=(ctr[fid]+P0+P1)/3
    fc=np.stack([np.bincount(fid,weights=w*tc[:,k],minlength=nF) for k in range(3)],1)/np.maximum(np.bincount(fid,weights=w,minlength=nF),1e-300)[:,None]
    nC=int(max(own.max(),nei.max()))+1; mag=np.linalg.norm(Sf,axis=1); nI=len(nei)
    num=np.zeros((nC,3)); den=np.zeros(nC)
    for k in range(3): num[:,k]=np.bincount(own,weights=mag*fc[:,k],minlength=nC)+np.bincount(nei,weights=mag[:nI]*fc[:nI,k],minlength=nC)
    den=np.bincount(own,weights=mag,minlength=nC)+np.bincount(nei,weights=mag[:nI],minlength=nC)
    cc=num/den[:,None]; inz=np.zeros(nC,bool); inz[zone]=True
    return dict(pts=pts,own=own,nei=nei,phi=phi,bphi=bphi,patches=patches,Sf=Sf,fc=fc,cc=cc,inzone=inz,nI=nI,U=Uc)
