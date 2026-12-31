# DO328JET v1.23 step 1 (v2) - lit legend / lamp layers clear of their unlit twins.
# the author 2026-10-25: "flickering on the SOV buttons" - "a shimmer but it does it when my head is stationary"; "Fire test causes weird
# flickering on fire lights".  141 cockpit '<X>_Lit' objects are drawn over an unlit twin '<X>' (the _Lit node is visibility-gated in the
# Interior XML; the twin is always drawn).
# v2 measures each pair against the twin's real surface (v1 used the twin's first face, wrong for 3D twins / shells):
#   flat lit   - rays from the lit face (corners, edge midpoints, centre, inner points) back along its normal onto the twin;
#   shell lit  - each lit vertex to the nearest twin point, signed by the twin face normal.
# Measured on v1.22: 106 flat pairs sit 0.45-0.60 mm in front (the author: "the new lighting on the overhead panel is great") - left alone.
# Changed:
#   - SOV annunciators: unlit LegH / LegV crossing bars were coplanar (both always drawn) -> LegV +0.5, LegH_Lit +1.0, LegV_Lit +1.5 mm
#     (relative to the LegH plane);
#   - fire handle faces: lit face 0.1 mm BEHIND the face (blended legend) -> 0.5 mm in front;
#   - console lights: lit face -0.15..+0.26 mm (partly inside the housing) -> min 0.45 mm in front;
#   - shells (lamp lenses, CVR TEST, gear lever lamp, audio keys, FGP arrows, pedestal flood lens) with median < 0.2 mm or any part
#     inside the twin: lit moved 0.3 mm (+ the depth of the deepest buried vertex, max 0.6 mm) toward the pilots' eyes;
#   - a move is limited to keep CLEAR in front (glass, guards; rays from the front-facing part); a flat lit that cannot reach FLAT_MIN
#     pushes its unlit twin back instead (a lit child of its twin is kept in place).
# Run in background Blender (main file read-only):  blender -b <main.blend> --factory-startup --python _v123_lit.py -- <report.json> [<out.blend>]
import bpy, json, sys, statistics
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

FLAT_MIN, FLAT_SET = 0.00045, 0.0005
SHELL_MED_OK, SHELL_SHIFT, SHELL_SHIFT_MAX = 0.0002, 0.0003, 0.0006
CLEAR = 0.00015
SOV_SET = {'LegV': 0.0005, 'LegH_Lit': 0.0010, 'LegV_Lit': 0.0015}
EYES = [Vector((0.47, 3.93, 2.86)), Vector((-0.47, 3.93, 2.86))]      # pilot eye points (seat ref + ~0.77 m), Blender frame
SKIP_PREFIX = ('CUT', 'BAKE_', 'REF_', 'BP_', 'LIVE_', 'INT_EnvOccluder')
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
REPORT = argv[0] if argv else None
OUT = argv[1] if len(argv) > 1 else None
scene = bpy.context.scene
dg = bpy.context.evaluated_depsgraph_get()
D = bpy.data
mm = lambda x: round(x * 1000, 3)


def bvh_world(o):
    mw = o.matrix_world; me = o.data
    return BVHTree.FromPolygons([mw @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons])


def flat_info(o):
    me = o.data; mw = o.matrix_world
    n = (mw.to_3x3() @ me.polygons[0].normal).normalized(); c = mw @ me.polygons[0].center
    return max(abs((mw @ v.co - c).dot(n)) for v in me.vertices), n


def flat_samples(o):
    mw = o.matrix_world; me = o.data; pts = []
    for p in me.polygons:
        vs = [mw @ me.vertices[i].co for i in p.vertices]
        c = sum(vs, Vector()) / len(vs); pts.append(c)
        for i in range(len(vs)):
            a, b = vs[i], vs[(i + 1) % len(vs)]
            for t in (0.0, 0.5):
                q = a.lerp(b, t); pts += [q, q.lerp(c, 0.5), q.lerp(c, 0.15)]
    return pts


def flat_sep(L, B, n):
    bvh = bvh_world(B); s = []
    for p in flat_samples(L):
        hit = bvh.ray_cast(p + n * 0.02, -n, 0.06)
        if hit[0] is not None: s.append((p - hit[0]).dot(n))
    return s


def shell_sep(L, B):
    bvh = bvh_world(B); mw = L.matrix_world; s = []
    for v in L.data.vertices:
        p = mw @ v.co; q, nq, i, d = bvh.find_nearest(p)
        if q is not None: s.append(d if (p - q).dot(nq) >= 0 else -d)
    return s


def passable(obj, skip):
    nm = obj.name
    return nm in skip or nm.endswith('_Lit') or 'Click' in nm or nm.startswith(SKIP_PREFIX) or not obj.visible_get()


def free_along(pts, d, skip, maxd=0.01):
    best = maxd
    for pt in pts:
        o = pt + d * 1e-6; trav = 0.0
        for _ in range(10):
            hit, loc, nrm, idx, obj, _m = scene.ray_cast(dg, o, d, distance=maxd - trav)
            if not hit: break
            dist = (loc - pt).dot(d)
            if passable(obj, skip):
                o = loc + d * 1e-6; trav = dist; continue
            best = min(best, dist); break
    return best


def front_verts(o, d, thr=0.3):
    mw = o.matrix_world; r = mw.to_3x3()
    pts = [mw @ v.co for v in o.data.vertices if (r @ v.normal).normalized().dot(d) > thr]
    return pts or [mw @ v.co for v in o.data.vertices]


def move(o, v):
    o.matrix_world = Matrix.Translation(v) @ o.matrix_world


def move_twin(B, v, L):
    keep = L.matrix_world.copy() if L.parent == B else None
    move(B, v)
    if keep is not None:
        dg.update(); L.matrix_world = keep


def stats(s):
    return [mm(min(s)), mm(statistics.median(s)), mm(max(s))] if s else None


rep = {'sov': [], 'flat_moved': [], 'shell_moved': [], 'twin_back': [], 'limited': [], 'flat_ok': 0, 'shell_ok': [], 'normal_away': []}
pairs = []
for L in D.objects:
    if L.type == 'MESH' and L.name.endswith('_Lit') and L.data.polygons:
        B = D.objects.get(L.name[:-4])
        if B is not None and B.type == 'MESH' and B.data.polygons:
            pairs.append((L, B))
before = {}

# --- SOV annunciators: fixed layering relative to the LegH plane
sov = set()
for side in ('LH', 'RH'):
    base = 'OH_ICEFUEL_FUEL_SOV_%s_' % side
    H = D.objects[base + 'LegH']; _, n = flat_info(H)
    cH = H.matrix_world @ H.data.polygons[0].center
    if n.dot(sum(EYES, Vector()) / 2 - cH) < 0: n = -n
    for k, tgt in SOV_SET.items():
        o = D.objects[base + k]; sov.add(o.name)
        c = o.matrix_world @ o.data.polygons[0].center
        d0 = (c - cH).dot(n)
        move(o, n * (tgt - d0))
        rep['sov'].append([o.name, mm(d0), mm(tgt)])
    sov.add(H.name)
    dg.update()
    top = D.objects[base + 'LegV_Lit']
    rep['sov'].append(['%s free in front of LegV_Lit' % side, mm(free_along(flat_samples(top), n, {top.name, H.name} | sov))])
    rep['sov'].append(['%s free behind LegH' % side, mm(free_along(flat_samples(H), -n, sov))])
dg.update()

for L, B in pairs:
    if L.name in sov: continue
    pl, n = flat_info(L)
    meanEye = sum(EYES, Vector()) / 2
    cL = L.matrix_world @ L.data.polygons[0].center
    if pl <= 0.00005:                                           # flat lit face
        if n.dot(meanEye - cL) < 0: rep['normal_away'].append(L.name)
        s = flat_sep(L, B, n); before[L.name] = stats(s)
        if not s: continue
        mn = min(s)
        if mn >= FLAT_MIN - 1e-7:
            rep['flat_ok'] += 1; continue
        want = FLAT_SET - mn
        gap = free_along(flat_samples(L), n, {L.name, B.name})
        sh = max(0.0, min(want, gap - CLEAR))
        if sh > 1e-7: move(L, n * sh)
        ent = [L.name, stats(s), mm(sh), 'gap %.2f mm' % (gap * 1000)]
        if sh < want - 1e-6:
            rest = want - sh
            dg.update()
            back = free_along(front_verts(B, -n, 0.3), -n, {L.name, B.name})
            dB = max(0.0, min(rest, back - CLEAR))
            if dB > 1e-6:
                move_twin(B, -n * dB, L); rep['twin_back'].append([B.name, mm(dB), mm(back)])
            ent.append('twin back %.2f mm (room %.2f)' % (dB * 1000, back * 1000))
            if dB < rest - 1e-6: rep['limited'].append(L.name)
        rep['flat_moved'].append(ent)
    else:                                                       # shell lit (lens dome, cap, key, arrow)
        s = shell_sep(L, B); before[L.name] = stats(s)
        if not s: continue
        mn, md = min(s), statistics.median(s)
        if md >= SHELL_MED_OK and mn >= 0:
            rep['shell_ok'].append([L.name, stats(s)]); continue
        cen = L.matrix_world @ (sum((v.co for v in L.data.vertices), Vector()) / len(L.data.vertices))
        d = (meanEye - cen).normalized()
        want = min(SHELL_SHIFT_MAX, SHELL_SHIFT + max(0.0, -mn))
        gap = free_along(front_verts(L, d), d, {L.name, B.name})
        sh = max(0.0, min(want, gap - CLEAR))
        if sh > 1e-7: move(L, d * sh)
        rep['shell_moved'].append([L.name, stats(s), mm(sh), 'gap %.2f mm' % (gap * 1000), [round(x, 3) for x in d]])
        if sh < want - 1e-6: rep['limited'].append(L.name)
dg.update()

# --- verify every pair
after = {}
for L, B in pairs:
    pl, n = flat_info(L)
    after[L.name] = stats(flat_sep(L, B, n) if pl <= 0.00005 else shell_sep(L, B))
rep['after_flat_lowest'] = sorted([[k, v] for k, v in after.items() if v and k in before and flat_info(D.objects[k])[0] <= 0.00005],
                                  key=lambda t: t[1][0])[:10]
rep['after_shell'] = [[k, before.get(k), v] for k, v in after.items() if v and flat_info(D.objects[k])[0] > 0.00005]
rep['n_pairs'] = len(pairs)
rep['moved_objects'] = len(rep['flat_moved']) + len(rep['shell_moved']) + len(rep['twin_back']) + 6
if REPORT:
    json.dump(rep, open(REPORT, 'w'), indent=1)
if OUT:
    bpy.ops.wm.save_as_mainfile(filepath=OUT, copy=True)
print('V123LIT', json.dumps({k: (len(v) if isinstance(v, list) else v) for k, v in rep.items()}))
