#!/usr/bin/env python3
"""Minimal reader for binary OpenFOAM v1912 meshes / fields (label = 32 bit, scalar = 64 bit), numpy only.
Independent of the OpenFOAM function objects that produced the baseline numbers.

    m = Mesh("recon/ring_ccw_h077")          # single-domain (reconstructed) case
    p = m.vol_scalar("500", "p"); U = m.vol_vector("500", "U"); phi, phib = m.surface_scalar("500", "phi")
"""
import os, re
import numpy as np


def _list_at(buf, pos, dtype, ncomp=1):
    """binary list 'N\\n(' <N*ncomp items> ')' starting at/after pos -> (array, end position)"""
    mo = re.compile(rb"(\d+)\s*\(").search(buf, pos)
    n = int(mo.group(1)); a = mo.end()
    size = np.dtype(dtype).itemsize * n * ncomp
    arr = np.frombuffer(buf, dtype=dtype, count=n * ncomp, offset=a)
    if ncomp > 1:
        arr = arr.reshape(n, ncomp)
    return arr, a + size


def _body(path):
    buf = open(path, "rb").read()
    i = buf.index(b"}", buf.index(b"FoamFile")) + 1
    return buf, i


class Mesh:
    def __init__(self, case):
        self.case = case
        pm = os.path.join(case, "constant", "polyMesh")
        buf, i = _body(os.path.join(pm, "points")); self.points, _ = _list_at(buf, i, "<f8", 3)
        buf, i = _body(os.path.join(pm, "faces"))
        off, e = _list_at(buf, i, "<i4"); lab, _ = _list_at(buf, e, "<i4")
        self.f_off, self.f_lab = off.astype(np.int64), lab.astype(np.int64)
        buf, i = _body(os.path.join(pm, "owner")); self.owner = _list_at(buf, i, "<i4")[0].astype(np.int64)
        buf, i = _body(os.path.join(pm, "neighbour")); self.neigh = _list_at(buf, i, "<i4")[0].astype(np.int64)
        self.nf, self.nif, self.nc = len(self.owner), len(self.neigh), int(max(self.owner.max(), self.neigh.max())) + 1
        txt = open(os.path.join(pm, "boundary"), "rb").read().decode("latin1")
        self.patches = {}
        for mo in re.finditer(r"(\w+)\s*\{[^}]*?nFaces\s+(\d+);\s*startFace\s+(\d+);", txt):
            if mo.group(1) != "FoamFile":
                self.patches[mo.group(1)] = (int(mo.group(3)), int(mo.group(2)))
        self._geom()
        self.zones = {}
        zf = os.path.join(pm, "cellZones")
        if os.path.exists(zf):
            buf, i = _body(zf)
            for mo in re.finditer(rb"(\w+)\s*\{\s*type\s+cellZone;\s*cellLabels\s+List<label>\s*", buf):
                self.zones[mo.group(1).decode()] = _list_at(buf, mo.end(), "<i4")[0].astype(np.int64)

    def _geom(self):
        P, off, lab = self.points, self.f_off, self.f_lab
        nv = np.diff(off)
        fid = np.repeat(np.arange(self.nf), nv)
        p0 = P[lab]
        nxt = np.arange(len(lab)) + 1
        last = off[1:] - 1
        nxt[last] = off[:-1]
        p1 = P[lab[nxt]]
        fc0 = np.add.reduceat(p0, off[:-1], axis=0) / nv[:, None]
        c = fc0[fid]
        tri_n = 0.5 * np.cross(p1 - p0, c - p0)                     # triangle (p0, p1, c)
        Sf = np.add.reduceat(tri_n, off[:-1], axis=0)
        ta = np.linalg.norm(tri_n, axis=1)
        tc = (p0 + p1 + c) / 3.0
        sa = np.add.reduceat(ta, off[:-1])
        Cf = np.add.reduceat(tc * ta[:, None], off[:-1], axis=0) / np.maximum(sa, 1e-300)[:, None]
        self.Sf, self.Cf, self.magSf = Sf, Cf, np.linalg.norm(Sf, axis=1)
        own, nei, nc, nif = self.owner, self.neigh, self.nc, self.nif
        cnt = np.bincount(own, minlength=nc) + np.bincount(nei, minlength=nc)
        cc0 = np.zeros((nc, 3))
        for k in range(3):
            cc0[:, k] = (np.bincount(own, Cf[:, k], nc) + np.bincount(nei, Cf[:nif, k], nc)) / cnt
        pv_o = np.einsum("ij,ij->i", Sf, Cf - cc0[own]) / 3.0
        pv_n = -np.einsum("ij,ij->i", Sf[:nif], Cf[:nif] - cc0[nei]) / 3.0
        V = np.bincount(own, pv_o, nc) + np.bincount(nei, pv_n, nc)
        C = np.zeros((nc, 3))
        pc_o = 0.75 * Cf + 0.25 * cc0[own]; pc_n = 0.75 * Cf[:nif] + 0.25 * cc0[nei]
        for k in range(3):
            C[:, k] = (np.bincount(own, pv_o * pc_o[:, k], nc) + np.bincount(nei, pv_n * pc_n[:, k], nc)) / V
        self.V, self.C = V, C

    def patch_slice(self, name):
        s, n = self.patches[name]
        return slice(s, s + n)

    # ---------------- fields ----------------
    def _field(self, time, name, dtype_comp):
        buf, i = _body(os.path.join(self.case, str(time), name))
        j = buf.index(b"internalField", i)
        internal, e = _list_at(buf, j, "<f8", dtype_comp)
        bpos = buf.index(b"boundaryField", e)
        bvals = {}
        names = list(self.patches)
        locs = []
        for nm in names:
            mo = re.compile(rb"\n\s*" + nm.encode() + rb"\s*\{").search(buf, bpos)
            locs.append(mo.start() if mo else None)
        for k, nm in enumerate(names):
            if locs[k] is None:
                continue
            later = [x for x in locs if x is not None and x > locs[k]]
            end = min(later) if later else len(buf)
            seg_end = min(end, locs[k] + 400)                      # the header of the entry is text
            mt = re.compile(rb"type\s+(\w+);").search(buf, locs[k], seg_end)
            mv = re.compile(rb"value\s+nonuniform\s+List<\w+>\s*").search(buf, locs[k], end)
            mu = re.compile(rb"value\s+uniform\s+([^;]+);").search(buf, locs[k], min(end, locs[k] + 600))
            n = self.patches[nm][1]
            val = None
            if mv and mv.start() < locs[k] + 600:
                val = _list_at(buf, mv.end(), "<f8", dtype_comp)[0]
            elif mu:
                nums = [float(x) for x in re.findall(rb"[-+0-9.eE]+", mu.group(1))]
                val = np.tile(np.array(nums if dtype_comp > 1 else nums[:1]), (n, 1)) if dtype_comp > 1 else np.full(n, nums[0])
            bvals[nm] = (mt.group(1).decode() if mt else "?", val)
        return internal, bvals

    def vol_scalar(self, time, name):
        return self._field(time, name, 1)

    def vol_vector(self, time, name):
        return self._field(time, name, 3)

    def surface_scalar(self, time, name):
        return self._field(time, name, 1)
