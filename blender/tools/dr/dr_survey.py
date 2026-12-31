# Door-area pass (overnight 2026-11-16): read-only survey of the four items on main (background, nothing saved).
#   blender -b <main.blend> --python dr_survey.py -- <out.json>
import bpy, bmesh, sys, json, math, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
OUT = sys.argv[sys.argv.index('--') + 1:][0]
D = bpy.data; sc = bpy.context.scene; sc.frame_set(0); dg = bpy.context.evaluated_depsgraph_get()
R = {'file': D.filepath}
def wverts(o):
    M = o.matrix_world; return np.array([(M @ v.co)[:] for v in o.data.vertices])
def islands(me):
    par = list(range(len(me.vertices)))
    def f(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    for p in me.polygons:
        vs = list(p.vertices)
        for v in vs[1:]:
            a, b = f(vs[0]), f(v)
            if a != b: par[a] = b
    g = {}
    for p in me.polygons: g.setdefault(f(p.vertices[0]), []).append(p.index)
    return list(g.values())
def frame(P):
    c = P.mean(0); u, s, vt = np.linalg.svd(P - c); ax = vt
    pr = (P - c) @ ax.T
    return c, ax, pr.min(0), pr.max(0)
def mname(o, p):
    s = o.material_slots[p.material_index] if p.material_index < len(o.material_slots) else None
    return s.material.name if s and s.material else None
# ---------------------------------------------------------------- A. FSB symbols
A = {}
for n in ('CAB_FA_INFO_FSB', 'CAB_PSU_LitFSB_L', 'CAB_PSU_LitFSB_LA', 'CAB_PSU_LitFSB_LB', 'CAB_PSU_LitFSB_LC', 'CAB_PSU_LitFSB_LD', 'CAB_PSU_LitFSB_R',
          'CAB_FA_INFO_NS', 'CAB_PSU_LitNS_L'):
    o = D.objects[n]; me = o.data; W = wverts(o)
    isl = islands(me); rows = []
    for fl in isl:
        vi = sorted({v for fi in fl for v in me.polygons[fi].vertices}); P = W[vi]
        c, ax, lo, hi = frame(P)
        rows.append({'n_faces': len(fl), 'c': np.round(c, 4).tolist(), 'ax': np.round(ax, 4).tolist(), 'lo': np.round(lo, 4).tolist(), 'hi': np.round(hi, 4).tolist()})
    A[n] = {'mesh': me.name, 'mesh_users': me.users, 'faces': len(me.polygons), 'verts': len(me.vertices), 'islands': len(isl), 'rows': rows[:12],
            'matrix_identity': all(abs(o.matrix_world[i][j] - (1.0 if i == j else 0.0)) < 1e-6 for i in range(4) for j in range(4)),
            'parent': o.parent.name if o.parent else None, 'anim': bool(o.animation_data and o.animation_data.action)}
    if n in ('CAB_FA_INFO_FSB', 'CAB_PSU_LitFSB_L', 'CAB_FA_INFO_NS'):
        fl = isl[0]; vi = sorted({v for fi in fl for v in me.polygons[fi].vertices}); P = W[vi]; c, ax, lo, hi = frame(P)
        loc = {v: ((W[v] - c) @ ax[0], (W[v] - c) @ ax[1]) for v in vi}
        A[n]['poly2d'] = [[[round(loc[v][0], 5), round(loc[v][1], 5)] for v in me.polygons[fi].vertices] for fi in fl]
R['fsb'] = A
# ---------------------------------------------------------------- B. rail
o = D.objects['DOOR_MainRailsStowed_L']; me = o.data; W = wverts(o); isl = islands(me); comps = []
for k, fl in enumerate(isl):
    vi = sorted({v for fi in fl for v in me.polygons[fi].vertices}); P = W[vi]
    comps.append({'k': k, 'mat': mname(o, me.polygons[fl[0]]), 'faces': len(fl), 'verts': len(vi), 'lo': np.round(P.min(0), 4).tolist(), 'hi': np.round(P.max(0), 4).tolist()})
R['rail'] = {'matrix': [list(r) for r in o.matrix_world], 'parent': o.parent.name if o.parent else None, 'comps': comps}
tubes = [(k, fl) for k, fl in enumerate(isl) if mname(o, me.polygons[fl[0]]) == 'M_Chrome']
fwd = min(tubes, key=lambda t: np.mean([W[v][1] for fi in t[1] for v in me.polygons[fi].vertices]))
vi = sorted({v for fi in fwd[1] for v in me.polygons[fi].vertices}); P = W[vi]
prof = []
for z0 in np.arange(P[:, 2].min(), P[:, 2].max() + 1e-6, 0.01):
    m = (P[:, 2] >= z0) & (P[:, 2] < z0 + 0.01)
    if m.sum() >= 3: prof.append([round(float(z0 + 0.005), 3), round(float(P[m, 0].mean()), 4), round(float(P[m, 1].mean()), 4), int(m.sum())])
R['rail']['fwd_comp'] = fwd[0]; R['rail']['fwd_profile'] = prof
# nearby objects: min distance from the fwd tube's lower part (WL 2.25-2.8) to cabin objects at frame 0
low = P[(P[:, 2] > 2.25) & (P[:, 2] < 2.8)]
near = {}
for on in D.objects:
    if on.type != 'MESH' or on.name == o.name or not on.data.polygons: continue
    bb = [on.matrix_world @ Vector(c) for c in on.bound_box]; lo = np.min(np.array([b[:] for b in bb]), 0); hi = np.max(np.array([b[:] for b in bb]), 0)
    if (lo <= low.max(0) + 0.15).all() and (hi >= low.min(0) - 0.15).all():
        ev = on.evaluated_get(dg); m2 = ev.to_mesh(); MW = on.matrix_world
        bvh = BVHTree.FromPolygons([MW @ v.co for v in m2.vertices], [list(p.vertices) for p in m2.polygons], epsilon=0.0)
        dmin = min(bvh.find_nearest(Vector(p))[3] for p in low[::3]); ev.to_mesh_clear()
        near[on.name] = round(float(dmin), 4)
R['rail']['near_low_tube'] = dict(sorted(near.items(), key=lambda kv: kv[1])[:25])
# ---------------------------------------------------------------- C. flip step
C = {}
for n in ('DOOR_MainFlipStep_L', 'DOOR_MainFlipStepUnder_L', 'DOOR_MainStairs_L', 'DOOR_MainStructure_L', 'DOOR_Main_L', 'DOOR_MainStepLights_L'):
    ob = D.objects.get(n)
    if ob is None: continue
    me = ob.data; W = wverts(ob); per = {}
    for p in me.polygons:
        k = mname(ob, p); per.setdefault(k, []).extend(p.vertices)
    C[n] = {'parent': ob.parent.name if ob.parent else None, 'action': ob.animation_data.action.name if ob.animation_data and ob.animation_data.action else None,
            'loc': list(ob.location), 'rot': list(ob.rotation_euler), 'mats': {k: {'n': len(v), 'lo': np.round(W[v].min(0), 4).tolist(), 'hi': np.round(W[v].max(0), 4).tolist()} for k, v in per.items()},
            'props': {k: str(ob[k])[:200] for k in ob.keys()}}
    if n == 'DOOR_MainFlipStepUnder_L':
        isl = islands(me); rows = []
        for fl in isl:
            vi = sorted({v for fi in fl for v in me.polygons[fi].vertices}); Q = W[vi]
            rows.append({'mat': mname(ob, me.polygons[fl[0]]), 'faces': len(fl), 'lo': np.round(Q.min(0), 4).tolist(), 'hi': np.round(Q.max(0), 4).tolist()})
        C[n]['islands_n'] = len(isl); C[n]['islands_big'] = sorted(rows, key=lambda r: -r['faces'])[:12]
        C[n]['islands_white'] = [r for r in rows if r['mat'] in ('M_StairWhite', 'M_PlacardWhite')]
R['flip'] = C
# ---------------------------------------------------------------- D. baggage door liner + cargo lining islands
o = D.objects['DOOR_BaggageLiner_L']; me = o.data; W = wverts(o); uv = me.uv_layers.get('UV_TEX'); per = {}
for p in me.polygons:
    k = mname(o, p); d = per.setdefault(k, {'n': 0, 'area': 0.0, 'nrm': np.zeros(3), 'vi': set(), 'uv': []})
    d['n'] += 1; d['area'] += p.area; d['nrm'] += np.array((o.matrix_world.to_3x3() @ p.normal)[:]) * p.area; d['vi'].update(p.vertices)
    if uv: d['uv'] += [tuple(uv.data[li].uv) for li in p.loop_indices]
R['liner'] = {k: {'n': d['n'], 'area': round(d['area'], 4), 'nrm': np.round(d['nrm'] / max(np.linalg.norm(d['nrm']), 1e-9), 3).tolist(),
                  'lo': np.round(W[sorted(d['vi'])].min(0), 4).tolist(), 'hi': np.round(W[sorted(d['vi'])].max(0), 4).tolist(),
                  'uv_lo': np.round(np.min(d['uv'], 0), 4).tolist() if d['uv'] else None, 'uv_hi': np.round(np.max(d['uv'], 0), 4).tolist() if d['uv'] else None}
               for k, d in per.items()}
R['liner_props'] = {k: str(o[k])[:200] for k in o.keys()}; R['liner_parent'] = o.parent.name if o.parent else None
R['liner_mesh_users'] = me.users
BL = D.objects['BAG_Lining']; me = BL.data; W = wverts(BL); uv = me.uv_layers['UV_TEX']; ts = list(BL.get('tex_slots') or [])
R['bag_lining'] = {'tex_slots': ts, 'faces': len(me.polygons), 'mats': [s.material.name if s.material else None for s in BL.material_slots]}
# UV islands (by shared UV coords on shared verts) of the textured faces
faces = [p for p in me.polygons if mname(BL, p) in ts]
key = {}
par = {}
def f2(i):
    while par[i] != i: par[i] = par[par[i]]; i = par[i]
    return i
for p in faces:
    par[p.index] = p.index
edge_owner = {}
for p in faces:
    for li in p.loop_indices:
        l = me.loops[li]; v = l.vertex_index; u = tuple(np.round(uv.data[li].uv, 5))
        k_ = (v, u)
        if k_ in edge_owner:
            a, b = f2(edge_owner[k_]), f2(p.index)
            if a != b: par[a] = b
        else: edge_owner[k_] = p.index
grp = {}
for p in faces: grp.setdefault(f2(p.index), []).append(p)
rows = []
for g in grp.values():
    aw = sum(p.area for p in g); vi = sorted({v for p in g for v in p.vertices}); Q = W[vi]
    us = np.array([uv.data[li].uv[:] for p in g for li in p.loop_indices])
    au = 0.0
    for p in g:
        q = [uv.data[li].uv for li in p.loop_indices]
        for t in range(1, len(q) - 1): au += abs((q[t] - q[0]).cross(q[t + 1] - q[0])) / 2
    nrm = np.sum([np.array((BL.matrix_world.to_3x3() @ p.normal)[:]) * p.area for p in g], 0)
    rows.append({'faces': len(g), 'area_m2': round(aw, 4), 'px_per_m': round(2048 * math.sqrt(au / max(aw, 1e-9)), 1), 'nrm': np.round(nrm / max(np.linalg.norm(nrm), 1e-9), 3).tolist(),
                 'lo': np.round(Q.min(0), 3).tolist(), 'hi': np.round(Q.max(0), 3).tolist(), 'uv_lo': np.round(us.min(0), 4).tolist(), 'uv_hi': np.round(us.max(0), 4).tolist(),
                 'mats': sorted({mname(BL, p) for p in g})})
R['bag_lining']['islands'] = sorted(rows, key=lambda r: -r['area_m2'])[:12]
import json as _j
ts_json = _j.load(open(r"C:\dev\do328jet\blender\tools\ext5\texsets_draft.json", encoding='utf-8'))
R['texsets_with_bag'] = {k: [x for x in v.get('objects', []) if 'Bag' in x or 'BAG' in x] for k, v in ts_json.items() if isinstance(v, dict)}
json.dump(R, open(OUT, 'w'), indent=1, default=float)
print('DR_SURVEY_DONE')
