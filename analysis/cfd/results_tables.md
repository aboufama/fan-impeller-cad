| run | case | mesh (cells) | rot. | back pr. Pa | Q m3/s | CFM | air to | shaft W | thrust on rotor N | iters | Q band % | conv. |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `duct_ccw_h102` | duct | duct_h102 (362 k) | CCW | 0.0 | 0.0987 | 209 | -Z | 2.63 | +0.355 | 700 | 2.69 | no |
| `duct_cw_h102` | duct | duct_h102 (362 k) | CW | 0.0 | 0.0894 | 190 | +Z | 2.04 | -0.162 | 800 | 0.91 | yes |
| `open_ccw_h077` | open | open_h077 (543 k) | CCW | 0.0 | 0.0850 | 180 | -Z | 3.47 | +0.558 | 500 | 0.01 | yes |
| `open_cw_h077` | open | open_h077 (543 k) | CW | 0.0 | 0.0682 | 144 | +Z | 1.86 | -0.140 | 500 | 10.53 | no |
| `ring250_ccw_h102` | ring250 | ring250_h102 (327 k) | CCW | 0.0 | 0.0828 | 175 | -Z | 3.13 | +0.500 | 300 | 0.45 | yes |
| `ring250_cw_h102` | ring250 | ring250_h102 (327 k) | CW | 0.0 | 0.0637 | 135 | +Z | 1.82 | -0.141 | 800 | 8.96 | no |
| `ringR_ccw_h102` | ringR | ringR_h102 (322 k) | CCW | 0.0 | 0.0892 | 189 | -Z | 3.14 | +0.492 | 300 | 0.14 | yes |
| `ringR_cw_h102` | ringR | ringR_h102 (322 k) | CW | 0.0 | 0.0810 | 172 | +Z | 1.83 | -0.130 | 350 | 28.06 | no |
| `ring_ccw_h060` | ring | h060 (863 k) | CCW | 0.0 | 0.0819 | 174 | -Z | 2.72 | +0.420 | 500 | 1.72 | yes |
| `ring_ccw_h077` | ring | h077 (546 k) | CCW | 0.0 | 0.0831 | 176 | -Z | 2.78 | +0.429 | 500 | 0.45 | yes |
| `ring_ccw_h077_bp10` | ring | h077 (546 k) | CCW | 10.0 | 0.0406 | 86 | -Z | 2.84 | +0.611 | 250 | 9.05 | no |
| `ring_ccw_h077_bp2p5` | ring | h077 (546 k) | CCW | 2.5 | 0.0748 | 158 | -Z | 2.81 | +0.465 | 250 | 1.46 | yes |
| `ring_ccw_h077_bp5` | ring | h077 (546 k) | CCW | 5.0 | 0.0666 | 141 | -Z | 2.68 | +0.458 | 500 | 28.83 | no |
| `ring_ccw_h102` | ring | h102 (314 k) | CCW | 0.0 | 0.0820 | 174 | -Z | 2.80 | +0.430 | 500 | 0.14 | yes |
| `ring_ccw_h102_ke` | ring | h102 (314 k) | CCW | 0.0 | 0.0829 | 176 | -Z | 2.85 | +0.434 | 500 | 0.37 | yes |
| `ring_ccw_h102_lam` | ring | h102 (314 k) | CCW | 0.0 | 0.0832 | 176 | -Z | 2.81 | +0.444 | 150 | 0.20 | yes |
| `ring_cw_h060` | ring | h060 (863 k) | CW | 0.0 | 0.0740 | 157 | +Z | 1.77 | -0.157 | 1000 | 10.43 | no |
| `ring_cw_h077` | ring | h077 (546 k) | CW | 0.0 | 0.0840 | 178 | +Z | 1.92 | -0.153 | 800 | 0.05 | yes |
| `ring_cw_h077_bp2p5` | ring | h077 (546 k) | CW | 2.5 | 0.0748 | 159 | +Z | 2.02 | -0.208 | 250 | 0.86 | yes |
| `ring_cw_h077_bp5` | ring | h077 (546 k) | CW | 5.0 | 0.0581 | 123 | +Z | 2.31 | -0.304 | 250 | 1.11 | yes |
| `ring_cw_h102` | ring | h102 (314 k) | CW | 0.0 | 0.0830 | 176 | +Z | 1.93 | -0.156 | 500 | 1.69 | yes |
| `ring_cw_h102_lam` | ring | h102 (314 k) | CW | 0.0 | 0.0850 | 180 | +Z | 1.92 | -0.156 | 200 | 1.44 | yes |

| mesh | background cell mm | cells | blade-surface cell mm | tip-gap cell mm | max non-orth. deg | max skewness | max aspect | checkMesh |
|---|---|---|---|---|---|---|---|---|
| `mesh_duct_h102` | 102.4 | 362042 | 0.80 | 1.60 | 64.9 | 2.39 | 5.6 | Mesh OK |
| `mesh_h060` | 60.0 | 863303 | 0.47 | 1.88 | 65.0 | 2.99 | 5.1 | Mesh OK |
| `mesh_h077` | 76.8 | 545716 | 0.60 | 2.40 | 65.0 | 2.59 | 5.0 | Mesh OK |
| `mesh_h102` | 102.4 | 313647 | 0.80 | 3.20 | 65.0 | 2.39 | 5.6 | Mesh OK |
| `mesh_open_h077` | 76.8 | 542867 | 0.60 | 2.40 | 65.0 | 2.39 | 5.0 | Mesh OK |
| `mesh_ring250_h102` | 102.4 | 327284 | 0.80 | 3.20 | 65.0 | 2.39 | 5.6 | Mesh OK |
| `mesh_ringR_h102` | 102.4 | 322074 | 0.80 | 3.20 | 65.0 | 2.39 | 5.6 | Mesh OK |

Housing variants, free delivery, k-omega SST ("Q / ring" = relative to the sharp 9 in ring on the same mesh size):

| variant | opening mm | length mm | lips | tip gap mm | rot. | Q m3/s | CFM | Q / ring | shaft W | rotor thrust N | total thrust N | rotor share | behaves as | settled |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ring (`ring_ccw_h077`) | 228.6 | 45 | sharp | 8.9 | CCW | 0.0831 | 176 | 1.00 | 2.78 | 0.429 | 0.442 | 0.97 | propeller in a hole | yes |
| ring (`ring_cw_h077`) | 228.6 | 45 | sharp | 8.9 | CW | 0.0840 | 178 | 1.00 | 1.92 | 0.153 | -0.007 | - | radial discharge along the wall (net axial force about zero) | yes |
| ringR (`ringR_ccw_h102`) | 228.6 | 45 | r = 15 mm | 8.9 | CCW | 0.0892 | 189 | 1.09 | 3.14 | 0.492 | 0.533 | 0.92 | propeller in a hole | yes |
| ringR (`ringR_cw_h102`) | 228.6 | 45 | r = 15 mm | 8.9 | CW | 0.0810 | 172 | 0.98 | 1.83 | 0.130 | 0.147 | 0.88 | propeller in a hole | no |
| ring250 (`ring250_ccw_h102`) | 250.0 | 45 | sharp | 19.6 | CCW | 0.0828 | 175 | 1.01 | 3.13 | 0.500 | 0.504 | 0.99 | propeller in a hole | yes |
| ring250 (`ring250_cw_h102`) | 250.0 | 45 | sharp | 19.6 | CW | 0.0637 | 135 | 0.77 | 1.82 | 0.141 | 0.131 | 1.08 | propeller in a hole | no |
| duct (`duct_ccw_h102`) | 216.8 | 85 | r = 15 mm | 3.0 | CCW | 0.0987 | 209 | 1.20 | 2.63 | 0.355 | 0.453 | 0.78 | between duct and propeller | no |
| duct (`duct_cw_h102`) | 216.8 | 85 | r = 15 mm | 3.0 | CW | 0.0894 | 190 | 1.08 | 2.04 | 0.162 | 0.236 | 0.69 | between duct and propeller | yes |
| open (`open_ccw_h077`) | - | - | - | - | CCW | 0.0850 | 180 | 1.02 | 3.47 | 0.558 | 0.558 | 1.00 | - | yes |
| open (`open_cw_h077`) | - | - | - | - | CW | 0.0682 | 144 | 0.81 | 1.86 | 0.140 | 0.140 | 1.00 | - | no |

Closure check (restart of the converged k-omega SST field):

| run | closure | rot. | Q m3/s | change of Q % | shaft W | change % | rotor thrust N | change % | iters | Q band % | settled |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `ring_ccw_h102_ke` | kEpsilon | CCW | 0.0829 | +1.1 | 2.85 | +1.8 | 0.434 | +1.0 | 500 | 0.37 | yes |
| `ring_ccw_h102_lam` | laminar | CCW | 0.0832 | +1.4 | 2.81 | +0.4 | 0.444 | +3.2 | 150 | 0.20 | yes |
| `ring_cw_h102_lam` | laminar | CW | 0.0850 | +2.4 | 1.92 | -0.8 | 0.156 | -0.4 | 200 | 1.44 | yes |

Momentum diagnosis (forces of the bodies ON THE AIR in the flow direction; J = axial momentum flux, I = J + pressure integral; exit = plane 1 mm outside the downstream end of the opening; D = diameter of the top-hat jet with the same forward flow and momentum flux; for the open rotor the reference area is the rotor disc):

| run | Q m3/s | U mean in opening m/s | F rotor N (p / visc.) | F ring N | F wall N | F total N | rotor share | J exit N | I exit N | D exit mm | jet area / opening | I 0.1 m N | I 0.3 m N | D 0.1 m mm | D 0.3 m mm | Q duct limit | Q propeller limit | verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `ring_ccw_h060` | 0.0819 | 2.00 | 0.420 (0.425 / -0.006) | 0.009 | 0.004 | 0.433 | 0.97 | 0.663 | 0.424 | 159 | 0.48 | 0.410 | 0.419 | 213 | 349 | 0.1216 | 0.0781 | propeller in a hole |
| `ring_ccw_h077` | 0.0831 | 2.02 | 0.429 (0.434 / -0.005) | 0.010 | 0.004 | 0.442 | 0.97 | 0.664 | 0.429 | 160 | 0.49 | 0.426 | 0.419 | 206 | 343 | 0.1230 | 0.0790 | propeller in a hole |
| `ring_ccw_h102` | 0.0820 | 2.00 | 0.430 (0.435 / -0.005) | 0.010 | 0.006 | 0.445 | 0.96 | 0.661 | 0.422 | 161 | 0.50 | 0.417 | 0.400 | 199 | 336 | 0.1234 | 0.0791 | propeller in a hole |
| `ring_ccw_h102_ke` | 0.0829 | 2.02 | 0.434 (0.440 / -0.006) | 0.010 | 0.008 | 0.452 | 0.96 | 0.674 | 0.428 | 163 | 0.51 | 0.429 | 0.432 | 202 | 349 | 0.1243 | 0.0795 | propeller in a hole |
| `ring_ccw_h102_lam` | 0.0832 | 2.03 | 0.444 (0.448 / -0.004) | 0.011 | 0.010 | 0.465 | 0.95 | 0.662 | 0.440 | 161 | 0.50 | 0.432 | 0.396 | 195 | 320 | 0.1261 | 0.0803 | propeller in a hole |
| `ring_cw_h060` | 0.0740 | 1.80 | 0.157 (0.163 / -0.007) | 0.006 | -0.014 | 0.149 | 1.05 | 0.324 | 0.179 | 170 | 0.55 | 0.152 | 0.130 | 349 | 642 | 0.0714 | 0.0477 | propeller in a hole |
| `ring_cw_h077` | 0.0840 | 2.05 | 0.153 (0.159 / -0.006) | -0.043 | -0.118 | -0.007 | - | 0.353 | -0.025 | 179 | 0.61 | -0.004 | 0.002 | 136 | - | - | 0.0472 | radial discharge along the wall (net axial force about zero) |
| `ring_cw_h102` | 0.0830 | 2.02 | 0.156 (0.161 / -0.005) | -0.032 | -0.125 | -0.001 | - | 0.344 | -0.015 | 178 | 0.60 | -0.017 | 0.003 | 209 | - | - | 0.0477 | radial discharge along the wall (net axial force about zero) |
| `ring_cw_h102_lam` | 0.0850 | 2.07 | 0.156 (0.160 / -0.005) | -0.044 | -0.119 | -0.007 | - | 0.351 | -0.030 | 179 | 0.61 | -0.009 | 0.002 | 148 | - | - | 0.0476 | radial discharge along the wall (net axial force about zero) |
| `ringR_ccw_h102` | 0.0892 | 2.17 | 0.492 (0.497 / -0.005) | 0.022 | 0.019 | 0.533 | 0.92 | 0.696 | 0.509 | 163 | 0.51 | 0.506 | 0.480 | 184 | 274 | 0.1350 | 0.0846 | propeller in a hole |
| `ringR_cw_h102` | 0.0810 | 1.97 | 0.130 (0.135 / -0.005) | 0.021 | -0.003 | 0.147 | 0.88 | 0.363 | 0.151 | 179 | 0.62 | 0.107 | 0.085 | 439 | 701 | 0.0709 | 0.0434 | propeller in a hole |
| `ring250_ccw_h102` | 0.0828 | 1.69 | 0.500 (0.505 / -0.005) | 0.006 | -0.001 | 0.504 | 0.99 | 0.702 | 0.488 | 163 | 0.42 | 0.464 | 0.438 | 219 | 409 | 0.1436 | 0.0853 | propeller in a hole |
| `ring250_cw_h102` | 0.0637 | 1.30 | 0.141 (0.146 / -0.005) | -0.001 | -0.010 | 0.131 | 1.08 | 0.338 | 0.124 | 169 | 0.46 | 0.093 | 0.102 | 334 | 581 | 0.0732 | 0.0453 | propeller in a hole |
| `duct_ccw_h102` | 0.0987 | 2.67 | 0.355 (0.361 / -0.006) | 0.081 | 0.017 | 0.453 | 0.78 | 0.640 | 0.449 | 168 | 0.60 | 0.430 | 0.430 | 251 | 395 | 0.1181 | 0.0719 | between duct and propeller |
| `duct_cw_h102` | 0.0894 | 2.42 | 0.162 (0.167 / -0.005) | 0.055 | 0.019 | 0.236 | 0.69 | 0.356 | 0.228 | 189 | 0.76 | 0.210 | 0.210 | 297 | 466 | 0.0851 | 0.0485 | between duct and propeller |
| `open_ccw_h077` | 0.0850 | - | 0.558 (0.563 / -0.005) | - | - | 0.558 | 1.00 | 0.693 | 0.540 | 161 | 0.58 | 0.533 | 0.526 | 196 | 282 | - | 0.0901 | - |
| `open_cw_h077` | 0.0682 | - | 0.140 (0.145 / -0.006) | - | - | 0.140 | 1.00 | 0.361 | 0.119 | 181 | 0.74 | 0.115 | 0.119 | 262 | 405 | - | 0.0451 | - |

Grille effect: fan curve of the sharp ring (mesh_h077) against dp = K rho/2 (Q/A)^2, A = 0.03602 m2:

| rot. | K | operating dp Pa | Q m3/s | CFM | Q / free delivery | beyond the last CFD point |
|---|---|---|---|---|---|---|
| CCW | 0.5 | 1.42 | 0.0784 | 166 | 0.94 | no |
| CCW | 1.0 | 2.57 | 0.0746 | 158 | 0.90 | no |
| CCW | 2.0 | 4.36 | 0.0687 | 146 | 0.83 | no |
| CW | 0.5 | 1.43 | 0.0787 | 167 | 0.94 | no |
| CW | 1.0 | 2.56 | 0.0744 | 158 | 0.89 | no |
| CW | 2.0 | 3.94 | 0.0652 | 138 | 0.78 | no |

Low / best / high per impeller, free delivery, 1250 rpm: this study's own estimates (error budget in results.json). For the sharp ring the reviewed values in the Result section are the ones to quote:

| case | rot. | air to | Q low | Q best | Q high (m3/s) | CFM low | CFM best | CFM high | band % | shaft W | rotor thrust N | twin unit CFM | 870 / twin |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ring | CCW | -Z | 0.0741 | 0.0823 | 0.0906 | 157 | 174 | 192 | 10 | 2.77 | 0.426 | 349 | 2.49 |
| ring | CW | +Z | 0.0700 | 0.0803 | 0.0906 | 148 | 170 | 192 | 13 | 1.88 | 0.155 | 340 | 2.56 |
| ringR | CCW | -Z | 0.0803 | 0.0892 | 0.0982 | 170 | 189 | 208 | 10 | 3.14 | 0.492 | 378 | 2.30 |
| ringR | CW | +Z | 0.0671 | 0.0810 | 0.0950 | 142 | 172 | 201 | 17 | 1.83 | 0.130 | 343 | 2.53 |
| ring250 | CCW | -Z | 0.0745 | 0.0828 | 0.0911 | 158 | 175 | 193 | 10 | 3.13 | 0.500 | 351 | 2.48 |
| ring250 | CW | +Z | 0.0567 | 0.0637 | 0.0707 | 120 | 135 | 150 | 11 | 1.82 | 0.141 | 270 | 3.22 |
| duct | CCW | -Z | 0.0888 | 0.0987 | 0.1087 | 188 | 209 | 230 | 10 | 2.63 | 0.355 | 418 | 2.08 |
| duct | CW | +Z | 0.0805 | 0.0894 | 0.0984 | 171 | 190 | 209 | 10 | 2.04 | 0.162 | 379 | 2.30 |
| open | CCW | -Z | 0.0640 | 0.0850 | 0.1059 | 136 | 180 | 224 | 25 | 3.47 | 0.558 | 360 | 2.42 |
| open | CW | +Z | 0.0573 | 0.0682 | 0.0791 | 121 | 144 | 168 | 16 | 1.86 | 0.140 | 289 | 3.01 |

Product estimate per impeller, with grilles (best: sharp ring x mean of sharp and rounded lips x grille K = 1; low / high: lowest low / highest high of ring, ringR, ring250 x grille K = 2 / K = 0.5, the duct at its best value as the favourable bound; see `product_estimate_per_impeller_1250rpm` in results.json):

| rot. | air to | Q low | Q best | Q high (m3/s) | CFM low | CFM best | CFM high | low set by | high set by | twin unit CFM low / best / high | 870 / twin best |
|---|---|---|---|---|---|---|---|---|---|---|---|
| CCW | -Z | 0.0578 | 0.0771 | 0.0931 | 123 | 163 | 197 | ring (reviewed band) | duct (best value) | 245 / 327 / 394 | 2.7 |
| CW | +Z | 0.0441 | 0.0703 | 0.0891 | 93 | 149 | 189 | ring250 | ringR | 187 / 298 / 378 | 2.9 |
