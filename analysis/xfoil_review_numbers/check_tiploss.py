#!/usr/bin/env python3
"""Reviewer: the two builders' Prandtl tip-loss numbers differ in sign for the flow.  Same solver, both conventions."""
import mystrip as ms, json
A, RA = ms.load_A(); B, RB = ms.load_B()
out = {}
for name, M, pk, R in (('A', A, 'high', RA), ('B', B, 'low', RB)):
    for kp in (0.5, 1.18, 2.0):
        o0 = M.operating(kp, pick=pk); o = M.operating(kp, pick=pk, tiploss='F')
        rep = [x for x in R['operating_points'] if abs(x['k_p'] - kp) < 1e-6][0]['with_prandtl_tip_loss']
        print('%s k_p %.2f: no tip loss %.1f CFM %.3f N | with F: flow as sum(v_a dA) %.1f CFM, as sum(F v_a dA) %.1f CFM, thrust %.3f N | builder reports %.1f CFM %.3f N' % (
            name, kp, o0['cfm'], o0['thrust_N'], o['cfm'], o['cfm_F'], o['thrust_N'], rep['cfm'], rep['thrust_N']))
        out['%s_%g' % (name, kp)] = dict(no=[o0['cfm'], o0['thrust_N']], F_va=[o['cfm'], o['thrust_N']], F_Fva=[o['cfm_F'], o['thrust_N']], reported=[rep['cfm'], rep['thrust_N']])
json.dump(out, open('check_tiploss.json', 'w'), indent=1)
