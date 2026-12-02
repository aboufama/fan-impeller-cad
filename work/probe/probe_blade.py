# Feasibility probe: B-spline mid-surface -> thickened solid blade -> fuse with revolved hub -> STEP/STL
import numpy as np, cadquery as cq, time
from OCP.gp import gp_Pnt
t0=time.time()
# synthetic blade mid-surface: 4-sided patch, v = span (root->tip), u = chord (left->right)
nu, nv = 13, 11
R0, R1 = 34.0, 92.0
grid=[]
for j in range(nv):
    s=j/(nv-1); r=R0-2+(R1-R0+2)*s
    chord=50*(1-0.55*s**3)+6            # rounded-ish tip handled later by trimming
    pitch=np.radians(35-15*s)
    row=[]
    for i in range(nu):
        t=i/(nu-1)-0.5
        x=t*chord*np.cos(pitch)
        z=t*chord*np.sin(pitch)+ 6*np.sin(np.pi*(t+0.5))*(1-0.3*s) - 8
        # wrap onto cylinder-ish: keep radial distance r along y
        row.append(cq.Vector(x, np.sqrt(max(r*r-x*x,1.0)), z))
    grid.append(row)
face=cq.Face.makeSplineApprox(grid, tol=1e-3, smoothing=None, minDeg=3, maxDeg=5)
print('face ok', face.isValid(), time.time()-t0)
solid=face.thicken(1.4)
print('thicken', type(solid), solid.isValid(), solid.Volume())
# hub: revolve profile
prof=[(3,0),(12,0),(12,-3),(26,-3),(26,0),(33,0),(35,-2),(35,-26),(33.5,-26),(33.5,-1.5),(3,-1.5)]
hub=cq.Workplane('XZ').polyline(prof).close().revolve(360,(0,0,0),(0,1,0))
print('hub', hub.val().isValid(), hub.val().Volume())
blade=cq.Workplane(obj=solid)
fan=hub
for k in range(5):
    fan=fan.union(blade.rotate((0,0,0),(0,0,1),72*k))
# trim blade stubs inside the cup
inner=cq.Workplane('XY').workplane(offset=-26.5).circle(33.4).extrude(24.9)
fan=fan.cut(inner)
v=fan.val(); print('fan valid', v.isValid(), 'solids', len(fan.solids().vals()), 'vol', v.Volume(), time.time()-t0)
cq.exporters.export(fan,'probe.step'); cq.exporters.export(fan,'probe.stl',tolerance=0.05,angularTolerance=0.1)
import trimesh; m=trimesh.load('probe.stl'); print('stl watertight', m.is_watertight, len(m.faces), 'bodies', len(m.split()))
print('done', time.time()-t0)
