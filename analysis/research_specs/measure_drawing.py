import sys, numpy as np
from PIL import Image
im=np.array(Image.open(sys.argv[1]).convert('L')); dark=im<128
def runs(line):
    idx=np.where(line)[0]
    if len(idx)==0: return []
    br=np.where(np.diff(idx)>1)[0]
    starts=np.r_[idx[0],idx[br+1]]; ends=np.r_[idx[br],idx[-1]]
    return list(zip(starts.tolist(),ends.tolist()))
# scale: body width 23.4 in
mm_per_px = 23.4*25.4/1565.0
print('mm/px',mm_per_px)
cx=(112.5+778.5)/2; cy=(117.5+772.5)/2
print('centre',cx,cy)
for y in (int(cy)-5,int(cy),int(cy)+5):
    r=runs(dark[y]); print('row',y,[a for a in r if 280<=a[0]<=620])
for x in (int(cx)-5,int(cx),int(cx)+5):
    r=runs(dark[:,x]); print('col',x,[a for a in r if 250<=a[0]<=650])
# white-disk radius: largest all-white circle around centre
yy,xx=np.mgrid[0:dark.shape[0],0:dark.shape[1]]
rr=np.hypot(xx-cx,yy-cy)
d=rr[dark]; print('nearest dark pixel to centre: r=%.1f px = %.1f mm'%(d.min(), d.min()*mm_per_px))
# radial histogram of dark fraction
for r0 in range(80,360,8):
    m=(rr>=r0)&(rr<r0+8); print(r0, '%.0fmm'%(r0*mm_per_px), '%.2f'%dark[m].mean())
