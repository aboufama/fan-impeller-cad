#!/usr/bin/env python3
"""Reviewer check (3): the comparison with the CFD inflow, recomputed with mystrip.py from
analysis/flowviz/cfd_radial_profiles.json and each builder's polar tables."""
import json, numpy as np, mystrip as ms
prof = ms.cfd_profiles()
bf = prof['blade_force_per_radius']
rc = np.array(bf['r_mm']); fz = np.array(bf['dFz_dr']); mz = -np.array(bf['dMz_dr'])
print('CFD totals: file Fz %.4f N, Mz %.5f N m ; sum of the per-radius curve x 1 mm: %.4f N, %.5f N m' % (
    prof['blade_pressure_force_total_N']['Fz'], -prof['blade_pressure_force_total_N']['Mz_Nm'], fz.sum()*1e-3, mz.sum()*1e-3))
bands = ((39.9, 55), (55, 70), (70, 85), (85, 95), (95, 105.4))
out = {}
for name, loader in (('A', ms.load_A), ('B', ms.load_B)):
    M, R = loader()
    rep = R['with_cfd_inflow']
    c = M.cfd(prof, detail=True)
    ct = M.cfd(prof, how='trap+')
    print('=== %s: reported %.4f N %.5f N m | mine mid %.4f N %.5f N m | trap+ends %.4f N %.5f N m | flow of mean profile %.1f CFM | reversed from r %.2f mm, thrust there %.3f N' % (
        name, rep['thrust_N'], rep['torque_Nm'], c['thrust_N'], c['torque_Nm'], ct['thrust_N'], ct['torque_Nm'], c['flow_cfm'], c['reversed_from_mm'], c['thrust_reversed_N']))
    rr = M.r*1e3
    row = {}
    for lo, hi in bands:
        m = (rr >= lo) & (rr < hi); mc = (rc >= lo) & (rc < hi)
        x = float((c['dT']*M.dr)[m].sum()); xm = float((c['dM']*M.dr)[m].sum())
        print('   %5.1f-%5.1f mm: XFOIL %.3f N / CFD %.3f N (ratio %.2f) ; torque %.4f / %.4f' % (lo, hi, x, fz[mc].sum()*1e-3, x/(fz[mc].sum()*1e-3), xm, mz[mc].sum()*1e-3))
        row['%g-%g' % (lo, hi)] = [x, float(fz[mc].sum()*1e-3)]
    # radius by radius on the CFD bins
    xT = np.interp(rc, rr, c['dT'])
    inside = (rc >= rr[0]) & (rc <= rr[-1])
    d = xT[inside] - fz[inside]
    print('   radius by radius (CFD 1-mm bins inside the strips, n=%d): rms difference %.2f N/m, mean |diff| %.2f N/m, CFD mean %.2f N/m; correlation %.2f' % (
        inside.sum(), np.sqrt((d**2).mean()), np.abs(d).mean(), fz[inside].mean(), np.corrcoef(xT[inside], fz[inside])[0,1]))
    # alpha range and Cl by band
    for lo, hi in bands:
        m = (rr >= lo) & (rr < hi)
        print('      %5.1f-%5.1f: alpha %.1f..%.1f deg (mean %.1f), Cl mean %.2f, va mean %.2f m/s (above %.2f, below %.2f), vt %.2f' % (
            lo, hi, c['alpha'][m].min(), c['alpha'][m].max(), c['alpha'][m].mean(), c['cl'][m].mean(), c['va'][m].mean(), c['va_u'][m].mean(), c['va_d'][m].mean(), c['vt'][m].mean()))
    var = {}
    for label, kw in (('mean of both planes (builders)', {}),
                      ('upstream plane only', dict(mode='above')),
                      ('downstream plane only', dict(mode='below')),
                      ('upstream axial velocity, mean swirl', dict(mode='above_va_mean_vt')),
                      ('mean, reversed region clamped to v_a = 0', dict(reversed_rule='clamp')),
                      ('mean, reversed region excluded', dict(reversed_rule='exclude')),
                      ('mean, alpha -1 deg', dict(dalpha=-1.0)), ('mean, alpha +1 deg', dict(dalpha=1.0))):
        v = M.cfd(prof, **kw)
        var[label] = [v['thrust_N'], v['torque_Nm']]
        print('   %-45s T %.3f N  torque %.4f N m' % (label, v['thrust_N'], v['torque_Nm']))
    out[name] = dict(reported=[rep['thrust_N'], rep['torque_Nm']], mine=[c['thrust_N'], c['torque_Nm']], bands=row, variants=var)
json.dump(out, open('check_cfd.json', 'w'), indent=1)
