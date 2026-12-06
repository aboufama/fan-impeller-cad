import sys, os, importlib.util
sys.dont_write_bytecode = True
import numpy as np
W_DIR = '/home/user/fan-impeller-cad/analysis/xfoil_whatif_b'
spec = importlib.util.spec_from_file_location('wb', os.path.join(W_DIR, 'whatif.py'))
wb = importlib.util.module_from_spec(spec); spec.loader.exec_module(wb)
sb = wb.sb
ps = sb.PolarSet('n5')
if ps is None:
    for k in dir(sb):
        if isinstance(getattr(sb, k), sb.PolarSet): ps = getattr(sb, k); print('polarset', k)
r = wb.r; dr = wb.dr; N = wb.N
U = wb.OMEGA0 * r
vs = np.linspace(0.01, 15, 3001)
dT = np.zeros((len(vs), N)); dL = np.zeros((len(vs), N))
for j, va in enumerate(vs):
    W = np.hypot(U, va); phi = np.arctan2(va, U)
    alpha = np.degrees(wb.BETA0 - phi)
    cl, cd = wb.clcd(ps, alpha, W)
    dT[j] = cl*np.cos(phi) - cd*np.sin(phi)
    dL[j] = cl
def first_zero(col):
    i = np.where((col[:-1] > 0) & (col[1:] <= 0))[0]
    if not len(i): return np.nan
    i = i[0]; return vs[i] + (vs[i+1]-vs[i])*col[i]/(col[i]-col[i+1])
vT = np.array([first_zero(dT[:, k]) for k in range(N)])
vL = np.array([first_zero(dL[:, k]) for k in range(N)])
CFM = wb.CFM
print('nan T', np.isnan(vT).sum(), 'nan L', np.isnan(vL).sum())
for name, v in (('per-ring zero thrust', vT), ('per-ring zero lift', vL)):
    vv = np.nan_to_num(v, nan=0.0)
    Q = (vv*2*np.pi*r*dr).sum()
    print(name, 'CFM', Q*CFM if CFM < 1 else Q*CFM, Q/0.000471947)
print('uniform zero thrust', wb.zero_thrust_flow(ps, wb.offset_uniform(0)))
for rr in (45, 60, 75, 90, 95, 100, 104):
    k = np.argmin(abs(r*1000-rr)); print(rr, round(vT[k],2), round(vL[k],2))
print('--- section thrust at the uniform zero-thrust flow ---')
for q in (307.0, 315.6):
    o = wb.prescribed(ps, q, wb.offset_uniform(0), detail=True)
    s = o['sections']; d = s['dT_dr']
    neg = d < 0
    # contiguous signs
    edges = [round(r[0]*1000,1)]
    for k in range(1, N):
        if neg[k] != neg[k-1]: edges.append(round(r[k]*1000,1))
    print(q, 'thrust', round(o['thrust_N'],4), 'sign changes at r(mm):', edges, 'first sign neg?', neg[0])
    pos = (d*wb.dr)[~neg].sum(); ng = (d*wb.dr)[neg].sum()
    inner = (d*wb.dr)[(r<0.065)].sum()
    print('  push', round(pos,3), 'brake', round(ng,3), 'sum r<65mm', round(inner,3), 'sum r>92mm', round((d*wb.dr)[r>0.092].sum(),3))
