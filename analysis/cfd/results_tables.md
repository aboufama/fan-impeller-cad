| run | case | mesh (cells) | rot. | back pr. Pa | Q m3/s | CFM | air to | shaft W | thrust on rotor N | iters | Q band % | conv. |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `ring_ccw_h060` | ring | h060 (863 k) | CCW | 0.0 | 0.0819 | 174 | -Z | 2.72 | +0.420 | 500 | 1.72 | yes |
| `ring_ccw_h077` | ring | h077 (546 k) | CCW | 0.0 | 0.0831 | 176 | -Z | 2.78 | +0.429 | 500 | 0.45 | yes |
| `ring_ccw_h077_bp10` | ring | h077 (546 k) | CCW | 10.0 | 0.0406 | 86 | -Z | 2.85 | +0.611 | 250 | 9.05 | no |
| `ring_ccw_h077_bp2p5` | ring | h077 (546 k) | CCW | 2.5 | 0.0748 | 158 | -Z | 2.81 | +0.465 | 250 | 1.46 | yes |
| `ring_ccw_h077_bp5` | ring | h077 (546 k) | CCW | 5.0 | 0.0666 | 141 | -Z | 2.68 | +0.458 | 500 | 28.83 | no |
| `ring_ccw_h102` | ring | h102 (314 k) | CCW | 0.0 | 0.0820 | 174 | -Z | 2.80 | +0.430 | 500 | 0.14 | yes |
| `ring_cw_h060` | ring | h060 (863 k) | CW | 0.0 | 0.0740 | 157 | +Z | 1.77 | -0.157 | 1000 | 10.43 | no |
| `ring_cw_h077` | ring | h077 (546 k) | CW | 0.0 | 0.0840 | 178 | +Z | 1.92 | -0.153 | 800 | 0.05 | yes |
| `ring_cw_h077_bp2p5` | ring | h077 (546 k) | CW | 2.5 | 0.0748 | 159 | +Z | 2.02 | -0.208 | 250 | 0.86 | yes |
| `ring_cw_h077_bp5` | ring | h077 (546 k) | CW | 5.0 | 0.0581 | 123 | +Z | 2.31 | -0.304 | 250 | 1.11 | yes |
| `ring_cw_h102` | ring | h102 (314 k) | CW | 0.0 | 0.0830 | 176 | +Z | 1.93 | -0.156 | 500 | 1.69 | yes |

| mesh | background cell mm | cells | blade-surface cell mm | tip-gap cell mm | max non-orth. deg | max skewness | max aspect | checkMesh |
|---|---|---|---|---|---|---|---|---|
| `mesh_h060` | 60.0 | 863303 | 0.47 | 1.88 | 65.0 | 2.99 | 5.1 | Mesh OK |
| `mesh_h077` | 76.8 | 545716 | 0.60 | 2.40 | 65.0 | 2.59 | 5.0 | Mesh OK |
| `mesh_h102` | 102.4 | 313647 | 0.80 | 3.20 | 65.0 | 2.39 | 5.6 | Mesh OK |

Housing variants, free delivery, k-omega SST ("Q / ring" = relative to the sharp 9 in ring on the same mesh size):

| variant | opening mm | length mm | lips | tip gap mm | rot. | Q m3/s | CFM | Q / ring | shaft W | rotor thrust N | total thrust N | rotor share | behaves as | settled |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ring (`ring_ccw_h077`) | 228.6 | 45 | sharp | 8.9 | CCW | 0.0831 | 176 | 1.00 | 2.78 | 0.429 | 0.443 | 0.97 | propeller in a hole | yes |
| ring (`ring_cw_h077`) | 228.6 | 45 | sharp | 8.9 | CW | 0.0840 | 178 | 1.00 | 1.92 | 0.153 | -0.007 | -21.50 | radial discharge (duct by the force split) | yes |

Momentum diagnosis (forces of the bodies ON THE AIR in the flow direction; J = momentum flux, I = J + pressure integral over r < 0.5 m; D = diameter of the top-hat jet with the same flow and momentum flux):

| run | Q m3/s | U mean in opening m/s | F rotor N (p / visc.) | F ring N | F wall N | F total N | rotor share | J 0.1 m N | I 0.1 m N | I 0.3 m N | D 0.1 m mm | D 0.3 m mm | Q duct limit | Q propeller limit | verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `ring_ccw_h077` | 0.0831 | 2.02 | 0.429 (0.434 / -0.005) | 0.010 | 0.004 | 0.442 | 0.97 | 0.526 | 0.426 | 0.419 | 206 | 343 | 0.1230 | 0.0790 | propeller in a hole |
| `ring_cw_h077` | 0.0840 | 2.05 | 0.153 (0.159 / -0.006) | -0.043 | -0.118 | -0.007 | -21.50 | 0.033 | -0.004 | 0.002 | 136 | - | 0.0000 | 0.0472 | radial discharge (duct by the force split) |

Grille effect: fan curve of the sharp ring (mesh_h077) against dp = K rho/2 (Q/A)^2, A = 0.03602 m2:

| rot. | K | operating dp Pa | Q m3/s | CFM | Q / free delivery | beyond the last CFD point |
|---|---|---|---|---|---|---|
| CCW | 0.5 | 1.42 | 0.0784 | 166 | 0.94 | no |
| CCW | 1.0 | 2.57 | 0.0745 | 158 | 0.90 | no |
| CCW | 2.0 | 4.36 | 0.0687 | 146 | 0.83 | no |
| CW | 0.5 | 1.43 | 0.0787 | 167 | 0.94 | no |
| CW | 1.0 | 2.56 | 0.0744 | 158 | 0.89 | no |
| CW | 2.0 | 3.94 | 0.0652 | 138 | 0.78 | no |

Low / best / high per impeller, free delivery, 1250 rpm (error budget in results.json):

| case | rot. | air to | Q low | Q best | Q high (m3/s) | CFM low | CFM best | CFM high | band % | shaft W | rotor thrust N | twin unit CFM | 870 / twin |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ring | CCW | -Z | 0.0735 | 0.0823 | 0.0912 | 156 | 174 | 193 | 11 | 2.77 | 0.426 | 349 | 2.49 |
| ring | CW | +Z | 0.0696 | 0.0803 | 0.0911 | 147 | 170 | 193 | 13 | 1.88 | 0.155 | 340 | 2.56 |
