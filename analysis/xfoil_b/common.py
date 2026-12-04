"""Shared constants for the builder-B XFOIL strip estimate."""
import os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..'))
STL = os.path.join(REPO, 'deliverables', 'fan.stl')
CFD_PROFILES = os.path.join(REPO, 'analysis', 'flowviz', 'cfd_radial_profiles.json')

NB = 6                      # blades
R_HUB = 39.9e-3             # hub wall radius, m
R_TIP = 105.4e-3            # tip radius, m
R_BORE = 114.3e-3           # opening radius, m
RPM = 1250.0
OMEGA = 130.899694          # rad/s
RHO = 1.20                  # kg/m3
NU = 1.5e-5                 # m2/s
CFM = 2118.88               # CFM per m3/s
A_ANN = np.pi * (R_TIP ** 2 - R_HUB ** 2)   # bladed annulus area, m2 (0.0299)
N_SEC = 260                 # radial strips / cylinder cuts per blade
