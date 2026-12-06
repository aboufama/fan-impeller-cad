import sys, os, importlib.util
sys.dont_write_bytecode = True
import numpy as np
spec = importlib.util.spec_from_file_location('wb', '/home/user/fan-impeller-cad/analysis/xfoil_whatif_b/whatif.py')
wb = importlib.util.module_from_spec(spec); spec.loader.exec_module(wb)
ps = wb.sb.PolarSet('n5'); r = wb.r
for rr in (60, 75, 90):
    k = int(np.argmin(abs(r*1000-rr)))
    U = wb.OMEGA0*r[k]
    out = []
    for a in (-14, -10, -6, -4, -3, -2, -1, 0, 1, 2, 3, 4):
        alpha = np.full(wb.N, float(a)); W = np.full(wb.N, U)
        cl, cd = ps.clcd(wb.ALL, alpha, W)
        src = ps.source(wb.ALL, alpha)
        out.append(f'{a}:{cl[k]:.2f}/{cd[k]:.3f}/s{int(src[k])}')
    print(rr, 'pitch', round(np.degrees(wb.BETA0[k]),1), ' '.join(out))
