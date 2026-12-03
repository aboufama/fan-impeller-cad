"""Housing variants of the fan study (metres).  Shared by make_geometry.py, make_case.py and diag.py.

R      radius of the opening;  z_hi / z_lo  the two faces of the wall slab = the two ends of the opening
rf     radius of the rounded lips (0 = sharp edges);  r_lip  outer radius of the patch baffleRing (beyond: baffleWall)
r_mrf  radius of the MRF cylinder (z = -38 ... +3 mm in every variant).  It is 110 mm everywhere; in the duct
       (bore radius 108.4 mm) the zone therefore reaches the bore, which is declared a non-rotating patch
sfx    suffix of the surface files in geometry/ (baffleRing<sfx>.stl, baffleWall<sfx>.stl, ringEdges<sfx>.eMesh)
"""
R_TIP, R_HUB = 0.1054, 0.0400
VARIANTS = {
    # the baseline of the study: 9 in sharp-edged opening, 45 mm long, radial tip gap 8.9 mm
    "ring":    dict(R=0.1143, z_hi=0.005, z_lo=-0.040, rf=0.0,   r_lip=0.135, r_mrf=0.110,  sfx=""),
    # the same opening with both lips rounded (r = 15 mm): the opening is 45 mm long, 15 + 15 mm of it are the lips
    "ringR":   dict(R=0.1143, z_hi=0.005, z_lo=-0.040, rf=0.015, r_lip=0.135, r_mrf=0.110,  sfx="_ringR"),
    # sharp-edged 250 mm opening (front grille opening scaled from the manual drawing), radial tip gap 19.6 mm
    "ring250": dict(R=0.1250, z_hi=0.005, z_lo=-0.040, rf=0.0,   r_lip=0.145, r_mrf=0.110,  sfx="_ring250"),
    # "good housing": 216.8 mm bore (3 mm tip gap), 85 mm long (the depth of the product body), both lips rounded
    "duct":    dict(R=0.1084, z_hi=0.025, z_lo=-0.060, rf=0.015, r_lip=0.135, r_mrf=0.110,  sfx="_duct"),
}


def profile(v, narc=12):
    """(r, z) polyline of the patch baffleRing from the +Z face (r = r_lip) through the opening to the -Z face"""
    import math
    R, zh, zl, rf, rl = v["R"], v["z_hi"], v["z_lo"], v["rf"], v["r_lip"]
    if rf <= 0:
        return [(rl, zh), (R, zh), (R, zl), (rl, zl)]
    p = [(rl, zh)]
    for i in range(narc + 1):                      # quarter circle, centre (R + rf, zh - rf), 90 -> 180 deg
        a = math.radians(90 + 90 * i / narc)
        p.append((R + rf + rf * math.cos(a), zh - rf + rf * math.sin(a)))
    for i in range(narc + 1):                      # quarter circle, centre (R + rf, zl + rf), 180 -> 270 deg
        a = math.radians(180 + 90 * i / narc)
        p.append((R + rf + rf * math.cos(a), zl + rf + rf * math.sin(a)))
    p.append((rl, zl))
    return p
