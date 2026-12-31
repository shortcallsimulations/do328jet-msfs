# DO328JET v0.84 review build N: fastener head finder shared by the build and the renders (exec'd, needs bpy / bmesh / Vector / D / mm).
# v084m took the head axis from the area-weighted sum of the head's face normals - zero (noise) for a CLOSED head, so those heads came
# out at random angles.  Now: the axis is the normal of the plate face the head sits on (nearest face of another material, parallel to
# the head's thinnest direction), signed to the side the head is on; fallback = the thinnest direction (PCA), signed toward the crew eye.
import numpy as _np
EYE_MID = Vector((0.0, 4.15, 3.163))
HEAD_MATS = {'M_OH_Dzus', 'M_OH_Screw', 'M_PedScrew', 'M_PedDzus', 'M_PedKnob'}
SLOT_MATS = {'M_OH_Slot', 'M_PedSlot'}

def island_list(bm, mats, want):
    seen = set(); out = []
    for f in bm.faces:
        if f.index in seen or mats[f.material_index] not in want: continue
        mname = mats[f.material_index]; stack = [f]; comp = []; seen.add(f.index)
        while stack:
            g = stack.pop(); comp.append(g)
            for e in g.edges:
                for h in e.link_faces:
                    if h.index not in seen and mats[h.material_index] == mname: seen.add(h.index); stack.append(h)
        out.append((mname, comp))
    return out

def classify(oname, mname, r, nfaces):
    if mname == 'M_OH_Dzus': return 'dzus'
    if mname == 'M_OH_Screw': return 'phil' if r > 2.6 else 'slot_s'
    if mname in ('M_PedDzus', 'M_PedScrew'): return 'dzus' if r > 3.0 else 'phil_s'
    if mname == 'M_PedKnob' and oname.startswith('CKPT_PED_AUDIO') and 40 <= nfaces <= 52 and 3.3 < r < 3.9: return 'dzus'
    return None

def head_axis(o, bm, mats, comp, co, c):
    """(axis, how) in object space"""
    P = _np.array([tuple(p - c) for p in co]); w, V = _np.linalg.eigh(P.T @ P)
    a0 = Vector(tuple(V[:, 0])).normalized()
    ext = max(abs((p - c).dot(a0)) for p in co) + 0.004
    rad = max(((p - c) - a0 * (p - c).dot(a0)).length for p in co)
    own = {f.index for f in comp}; best = None
    for f in bm.faces:
        if f.index in own or mats[f.material_index] in HEAD_MATS or mats[f.material_index] in SLOT_MATS: continue
        if abs(f.normal.dot(a0)) < 0.9: continue
        fc = f.calc_center_median(); d = fc - c; up = d.dot(a0)
        if abs(up) > ext: continue
        if (d - a0 * up).length > 3 * rad + 0.003: continue
        # the plate face must lie under the head: the head's centre projected on the face plane falls inside (or near) the face
        n = f.normal; q = c - n * (c - fc).dot(n)
        if f.calc_area() > 1e-8 and not _inside(f, q, n, 0.6 * rad): continue
        if best is None or abs(up) < best[0]: best = (abs(up), f)
    ax, how = (best[1].normal.copy().normalized(), 'plate') if best else (a0, 'pca')
    mw = o.matrix_world; wc = mw @ c; wa = (mw.to_3x3() @ ax)      # every fastener here faces the crew: sign toward the eye
    return (ax if wa.dot(EYE_MID - wc) >= 0 else -ax), how

def _inside(f, q, n, tol):
    vs = [v.co for v in f.verts]
    for k in range(len(vs)):
        a, b = vs[k], vs[(k + 1) % len(vs)]
        e = b - a; el = e.length
        if el < 1e-12: continue
        # signed distance of q from edge a-b, positive inside for CCW faces (seen along n)
        if n.cross(e).normalized().dot(q - a) < -tol: return False
    return True

def find_heads(o, bm, mats):
    out = []
    for mname, comp in island_list(bm, mats, HEAD_MATS):
        vs = list({v for f in comp for v in f.verts}); co = [v.co.copy() for v in vs]
        c = sum(co, Vector()) / len(co)
        n, how = head_axis(o, bm, mats, comp, co, c)
        hs = [(p - c).dot(n) for p in co]; z0, z1 = min(hs), max(hs)
        base = c + n * z0
        r = max(((p - base) - n * (p - base).dot(n)).length for p in co) / mm
        kind = classify(o.name, mname, r, len(comp))
        if kind is None or (z1 - z0) / mm > 6 or r > 5.5: continue
        out.append({'mat': mname, 'faces': comp, 'base': base, 'n': n, 'r': r, 'h': (z1 - z0) / mm, 'kind': kind, 'how': how})
    return out
