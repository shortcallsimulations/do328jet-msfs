# ctypes wrapper for libsimp.so (simp.cpp)
import ctypes, os, numpy as np
_L = ctypes.CDLL(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'libsimp.so'))
_L.simplify.restype = ctypes.c_size_t
_L.simplify.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p, ctypes.c_size_t, ctypes.c_size_t, ctypes.c_float,
                        ctypes.c_void_p, ctypes.POINTER(ctypes.c_float), ctypes.c_void_p, ctypes.c_void_p]
def simplify(P, I, target_ntri, max_err, with_src=False):
    """P (n,3) float, I (m,3) int -> (I' (k,3) uint32, error metres, stats dict[, source triangle of each output triangle])"""
    P = np.ascontiguousarray(P, np.float32); I = np.ascontiguousarray(I, np.uint32).ravel()
    out = np.empty_like(I); err = ctypes.c_float(0); st = np.zeros(5, np.uint32); src = np.empty(len(I) // 3, np.uint32)
    n = _L.simplify(P.ctypes.data, len(P), I.ctypes.data, len(I), int(target_ntri) * 3, float(max_err), out.ctypes.data, ctypes.byref(err), st.ctypes.data, src.ctypes.data)
    r = (out[:n].reshape(-1, 3).copy(), float(err.value), dict(manifold=int(st[0]), border=int(st[1]), seam=int(st[2]), locked=int(st[3]), passes=int(st[4])))
    return r + (src[:n // 3].copy(),) if with_src else r

_L.set_normal_limit.argtypes = [ctypes.c_float]; _L.set_crease.argtypes = [ctypes.c_float]
def set_limits(normal_deg=0.0, crease_deg=0.0):
    """normal_deg: reject collapses that turn a triangle by more than this (0 = only flips); crease_deg: edges sharper than this keep
    their shape (crease quadrics; 0 = off)"""
    _L.set_normal_limit(float(normal_deg)); _L.set_crease(float(crease_deg))

_L.set_groups.argtypes = [ctypes.c_void_p, ctypes.c_float]
_groups_keep = [None]
def set_groups(g=None, weight=10.0):
    """per input triangle group id (UV island); edges between groups get seam quadrics with this weight (None = off)"""
    if g is None:
        _L.set_groups(None, 0.0); _groups_keep[0] = None
    else:
        a = np.ascontiguousarray(g, np.uint32); _groups_keep[0] = a; _L.set_groups(a.ctypes.data, float(weight))

_L.set_anchor.argtypes = [ctypes.c_float]
def set_anchor(k=0.0):
    """with set_groups: a vertex may only move off a UV island to within k * max_err of that island's original vertices (0 = off)"""
    _L.set_anchor(float(k))

_L.set_lock_border.argtypes = [ctypes.c_int]
def set_lock_border(on=False):
    _L.set_lock_border(1 if on else 0)

_L.set_border_amp.argtypes = [ctypes.c_float]
def set_border_amp(a=1.0):
    _L.set_border_amp(float(a))
