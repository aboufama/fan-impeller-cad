#!/usr/bin/env python3
"""Reviewer: load both builders' strip codes as modules (read-only use; their main() is never called, so nothing
of theirs is written) and build their baseline polar models."""
import importlib.util, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
DA = os.path.abspath(os.path.join(HERE, '..', 'xfoil_a'))
DB = os.path.abspath(os.path.join(HERE, '..', 'xfoil_b'))
sys.dont_write_bytecode = True


def _load(name, path, extra_path):
    sys.path.insert(0, extra_path)
    try:
        spec = importlib.util.spec_from_file_location(name, path)
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
    finally:
        sys.path.remove(extra_path)
    return m


_cache = {}


def A():
    """(thrust module, sections list, baseline Model, r_tip)"""
    if 'A' not in _cache:
        ta = _load('a_thrust', os.path.join(DA, 'thrust.py'), DA)
        S = json.load(open(os.path.join(DA, 'sections_a.json')))
        secs = S['sections']
        pols = [json.load(open(os.path.join(DA, 'polars', 'base', 'sec_%03d.json' % i))) for i in range(len(secs))]
        _cache['A'] = (ta, secs, pols, ta.Model(secs, pols), S['r_tip'] * 1e-3)
    return _cache['A']


def B():
    """(strip module, baseline PolarSet)"""
    if 'B' not in _cache:
        sb = _load('b_strip', os.path.join(DB, '03_strip.py'), DB)
        _cache['B'] = (sb, sb.PolarSet('n5'))
    return _cache['B']
