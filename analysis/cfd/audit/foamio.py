#!/usr/bin/env python3
"""Minimal independent reader for binary OpenFOAM (label=32, scalar=64) decomposed cases.  No OpenFOAM/VTK code involved."""
import re, os, numpy as np


def _hdr_end(b):
    i = b.find(b"FoamFile")
    j = b.find(b"}", i)
    return j + 1


def read_list(b, pos, dtype, ncomp=1):
    """read 'N\n(' + binary + ')' starting the search at pos; returns (array, endpos)"""
    mo = re.compile(rb"(\d+)\s*\(").search(b, pos)
    n = int(mo.group(1))
    a = np.frombuffer(b, dtype=dtype, count=n * ncomp, offset=mo.end())
    end = mo.end() + a.nbytes
    assert b[end:end + 1] == b")", (b[end:end + 10], n)
    if ncomp > 1:
        a = a.reshape(n, ncomp)
    return a, end + 1


def read_points(pm):
    b = open(f"{pm}/points", "rb").read()
    return read_list(b, _hdr_end(b), "<f8", 3)[0]


def read_labels(path):
    b = open(path, "rb").read()
    return read_list(b, _hdr_end(b), "<i4")[0]


def read_faces(pm):
    b = open(f"{pm}/faces", "rb").read()
    off, e = read_list(b, _hdr_end(b), "<i4")
    lab, e = read_list(b, e, "<i4")
    return off, lab


def read_boundary(pm):
    t = open(f"{pm}/boundary", "rb").read().decode("latin1")
    t = t[_hdr_end(t.encode("latin1")):]
    out = []
    for mo in re.finditer(r"(\w+)\s*\{([^}]*)\}", t):
        d = mo.group(2)
        nf = int(re.search(r"nFaces\s+(\d+)", d).group(1)); sf = int(re.search(r"startFace\s+(\d+)", d).group(1))
        ty = re.search(r"type\s+(\w+)", d).group(1)
        out.append(dict(name=mo.group(1), type=ty, nFaces=nf, startFace=sf))
    return out


def read_cellzone(pm, name="rotorZone"):
    b = open(f"{pm}/cellZones", "rb").read()
    i = b.find(name.encode() + b"\n", _hdr_end(b))
    if i < 0:
        i = b.find(name.encode(), _hdr_end(b))
    j = b.find(b"cellLabels", i)
    return read_list(b, j, "<i4")[0]


class Mesh:
    def __init__(self, procdir):
        pm = f"{procdir}/constant/polyMesh"
        self.pts = read_points(pm)
        self.off, self.lab = read_faces(pm)
        self.own = read_labels(f"{pm}/owner")
        self.nei = read_labels(f"{pm}/neighbour")
        self.bnd = read_boundary(pm)
        self.nF = len(self.off) - 1
        self.nI = len(self.nei)
        self.nC = int(max(self.own.max(), self.nei.max())) + 1
        self.zone = read_cellzone(pm)
        self.cellLevel = None
        try:
            b = open(f"{pm}/cellLevel", "rb").read()
            self.cellLevel = read_list(b, _hdr_end(b), "<i4")[0]
        except Exception as e:
            pass
        self._geom()

    def _geom(self):
        off, lab, P = self.off, self.lab, self.pts
        nv = np.diff(off)
        fid = np.repeat(np.arange(self.nF), nv)
        # face centre estimate = mean of points
        fc0 = np.zeros((self.nF, 3)); np.add.at(fc0, fid, P[lab]); fc0 /= nv[:, None]
        # triangles (p_i, p_i+1, fc0)
        nxt = np.arange(len(lab)) + 1
        last = off[1:] - 1
        nxt[last] = off[:-1]
        a = P[lab]; bb = P[lab[nxt]]; c = fc0[fid]
        tn = 0.5 * np.cross(bb - a, c - a)            # triangle area vectors (a,b,c)
        tc = (a + bb + c) / 3.0
        ta = np.linalg.norm(tn, axis=1)
        Sf = np.zeros((self.nF, 3)); np.add.at(Sf, fid, tn)
        sa = np.zeros(self.nF); np.add.at(sa, fid, ta)
        Cf = np.zeros((self.nF, 3)); np.add.at(Cf, fid, tc * ta[:, None])
        Cf /= np.maximum(sa, 1e-300)[:, None]
        self.Sf, self.Cf, self.magSf = Sf, Cf, np.linalg.norm(Sf, axis=1)
        # cells: estimate centre, then pyramids
        nC = self.nC
        ce = np.zeros((nC, 3)); cnt = np.zeros(nC)
        np.add.at(ce, self.own, Cf); np.add.at(cnt, self.own, 1)
        np.add.at(ce, self.nei, Cf[:self.nI]); np.add.at(cnt, self.nei, 1)
        ce /= cnt[:, None]
        V = np.zeros(nC); CC = np.zeros((nC, 3))
        pv = np.einsum("ij,ij->i", Sf, Cf - ce[self.own]) / 3.0
        np.add.at(V, self.own, pv); np.add.at(CC, self.own, (0.75 * Cf + 0.25 * ce[self.own]) * pv[:, None])
        pvn = np.einsum("ij,ij->i", -Sf[:self.nI], Cf[:self.nI] - ce[self.nei]) / 3.0
        np.add.at(V, self.nei, pvn); np.add.at(CC, self.nei, (0.75 * Cf[:self.nI] + 0.25 * ce[self.nei]) * pvn[:, None])
        self.V = V; self.C = CC / V[:, None]

    def patch(self, name):
        for p in self.bnd:
            if p["name"] == name:
                return slice(p["startFace"], p["startFace"] + p["nFaces"])
        raise KeyError(name)


def read_field(path, mesh):
    """returns (internal array, {patch: array or None, ...}, raw text of boundary entries)"""
    b = open(path, "rb").read()
    cls = re.search(rb"class\s+(\w+);", b).group(1).decode()
    nc = 3 if "Vector" in cls else 1
    i = b.find(b"internalField")
    mo = re.compile(rb"internalField\s+(uniform|nonuniform)").search(b, i)
    if mo.group(1) == b"uniform":
        internal, e = None, mo.end()
    else:
        internal, e = read_list(b, mo.end(), "<f8", nc)
    bf = {}
    k = b.find(b"boundaryField", e)
    for p in mesh.bnd:
        mo = re.compile(rb"\n\s*" + p["name"].encode() + rb"\s*\{").search(b, k)
        if not mo:
            bf[p["name"]] = (None, "missing"); continue
        # scan entry text until 'value' or closing brace (binary may contain braces, so go stepwise)
        pos = mo.end()
        txt_end = b.find(b"}", pos)
        seg = b[pos:txt_end]
        ty = re.search(rb"type\s+(\w+);", seg)
        ty = ty.group(1).decode() if ty else "?"
        mv = re.compile(rb"\bvalue\s+(uniform|nonuniform)\s*").search(b, pos)
        val = None
        if mv and mv.start() < txt_end + 1 or (mv and b"nonuniform" in seg):
            if mv.group(1) == b"nonuniform":
                if p["nFaces"] == 0 or re.match(rb"List<\w+>\s+0\s*\(\)", b[mv.end():mv.end() + 30]) or b[mv.end():mv.end()+1] == b"0":
                    val = np.zeros((0, nc)) if nc > 1 else np.zeros(0)
                else:
                    val, _ = read_list(b, mv.end(), "<f8", nc)
            else:
                s = b[mv.end():b.find(b";", mv.end())].decode().strip("() ")
                val = np.array([float(x) for x in s.split()])
        bf[p["name"]] = (val, ty)
    return internal, bf
