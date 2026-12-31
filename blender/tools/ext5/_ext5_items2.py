# DO328JET ext5 - small exterior items, batch 2 (wing + nose). Shared by the review build and the apply job.
#   canoes  v0.84 #16: the aft flap-track canoe parts (children of the flaps) stood 16-17 mm ABOVE the flap's upper surface near the flap
#           trailing edge (their top edge is straight while the flap thins to its TE) -> every canoe vertex inside the flap's planform is
#           kept >= 2 mm under the flap's upper surface (only the few vertices near the TE move).
#   wipers  v0.84 #10: the wiper hub sat 62 mm UNDER the NS4b nose skin and the lower arm clipped through it -> the hub and lower arm are
#           lifted along the shaft axis onto the skin (lift = skin envelope over the whole 0-72 deg sweep + clearance, a function of the
#           radius from the shaft, monotone, zero on the blade) -> the arm now rises out of the skin and bends down onto the glass; the
#           blade, the shaft axis, the sweep and the wiper mask are unchanged.
#   toeboard (found by the interior-poke scan): CKPT_FootwellFwd (v0.90d toe board, STA 2.852-2.862) reached BL +-0.80 and stood up to
#           ~7 cm OUT of the nose skin on both sides (dark triangles on the nose below the side windows) -> every vertex clamped to
#           >= 4 mm inside the skin's inner surface at its own (STA, WL); the plate stays flat (constant STA).
import bpy, bmesh, math, json
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
TAG = 'EXT5_ITEMS2_R2'
def _dg(): return bpy.context.evaluated_depsgraph_get()
def bvh(names):
    V = []; P = []
    for n in names:
        o = bpy.data.objects[n]; ev = o.evaluated_get(_dg()); me = ev.to_mesh(); M = o.matrix_world
        b = len(V); V += [M @ v.co for v in me.vertices]; P += [[b+i for i in p.vertices] for p in me.polygons]
        ev.to_mesh_clear()
    return BVHTree.FromPolygons(V, P, all_triangles=False)

# ------------------------------------------------------------------------------------------------ canoes
CANOES = ['WING_FlapCanoeAft_In_%s', 'WING_FlapCanoeAft_Out_%s', 'WING_FlapCanoeAft_End_%s']
def canoe_report(margin=0.0005):
    out = {}
    for s in 'LR':
        t = bvh(['WING_Flap_'+s])
        for c in CANOES:
            n = c % s; o = bpy.data.objects[n]; M = o.matrix_world; k = 0; worst = 0.0
            for v in o.data.vertices:
                p = M @ v.co
                loc = t.ray_cast(Vector((p.x, p.y, p.z+1.0)), Vector((0, 0, -1)), 2.0)[0]
                if loc is not None and p.z > loc.z - margin: k += 1; worst = max(worst, p.z-loc.z)
            out[n] = {'above_top': k, 'max_mm': round(worst*1000, 1)}
    return out
def fix_canoes(r, clr=0.002):
    moved = {}
    for s in 'LR':
        t = bvh(['WING_Flap_'+s])
        for c in CANOES:
            n = c % s; o = bpy.data.objects[n]; M = o.matrix_world; Mi = M.inverted(); k = 0; dmax = 0.0
            for v in o.data.vertices:
                p = M @ v.co
                loc = t.ray_cast(Vector((p.x, p.y, p.z+1.0)), Vector((0, 0, -1)), 2.0)[0]
                if loc is None: continue
                if p.z > loc.z - clr:
                    q = Vector((p.x, p.y, loc.z - clr)); dmax = max(dmax, p.z-q.z); v.co = Mi @ q; k += 1
            o.data.update(); moved[n] = {'moved': k, 'max_mm': round(dmax*1000, 1)}
    r['canoes'] = moved

# ------------------------------------------------------------------------------------------------ wipers
def _sweep(o):
    keys = [float(x) for x in o.get('anim_keys', (0.0, 36.0, 72.0))]
    return min([0.0]+keys), max([0.0]+keys)
def _skin_local(o, tree, pts):
    """local z of the outer skin above each local (x, y): ray down the shaft axis from 0.4 m above"""
    M = o.matrix_world; Z = (M.to_3x3() @ Vector((0, 0, 1))).normalized(); sc = (M.to_3x3() @ Vector((0, 0, 1))).length
    Mi = M.inverted(); out = []
    for (x, y) in pts:
        p0 = M @ Vector((x, y, 0.40))
        loc = tree.ray_cast(p0, -Z, 1.0)[0]
        out.append(None if loc is None else (Mi @ loc).z)
    return out
def wiper_clearance(name, step_deg=3.0):
    o = bpy.data.objects[name]; tree = bvh(['FUS_Fuselage']); a0, a1 = _sweep(o)
    V = [v.co.copy() for v in o.data.vertices]; worst = 0.0; n = 0
    a = a0
    while a <= a1 + 1e-6:
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        pts = [(c*v.x - s*v.y, s*v.x + c*v.y) for v in V]
        H = _skin_local(o, tree, pts)
        for v, h in zip(V, H):
            if h is not None and v.z < h - 0.0005: n += 1; worst = max(worst, h - v.z)
        a += step_deg
    return {'under_skin_vertex_angles': n, 'max_mm': round(worst*1000, 1), 'sweep': [a0, a1]}
def drape_wiper(name, clr_arm=0.002, embed_hub=0.004, hub_r=0.035, step_deg=3.0):
    o = bpy.data.objects[name]; me = o.data; tree = bvh(['FUS_Fuselage']); a0, a1 = _sweep(o)
    V = [v.co.copy() for v in me.vertices]
    rad = [math.hypot(v.x, v.y) for v in V]; ang = [math.atan2(v.y, v.x) for v in V]
    env = [-1e9]*len(V)
    a = a0
    while a <= a1 + 1e-6:
        th = math.radians(a)
        H = _skin_local(o, tree, [(r*math.cos(t+th), r*math.sin(t+th)) for r, t in zip(rad, ang)])
        env = [max(e, h) if h is not None else e for e, h in zip(env, H)]
        a += step_deg
    hub_floor = max(e for e, r in zip(env, rad) if r < hub_r)
    need = []
    for v, e, r in zip(V, env, rad):
        if r < hub_r: need.append((r, max(0.0, hub_floor - embed_hub - min(w.z for w, rr in zip(V, rad) if rr < hub_r))))
        elif e > -1e8: need.append((r, max(0.0, e + clr_arm - v.z)))
        else: need.append((r, 0.0))
    # monotone (non-increasing with radius) piecewise-linear lift through the per-vertex needs
    knots = sorted(set(round(r, 5) for r, d in need))
    suf = {}; m = 0.0
    for k in reversed(knots):
        m = max([m] + [d for r, d in need if round(r, 5) == k]); suf[k] = m
    last = max([k for k in knots if suf[k] > 1e-6] + [0.0])
    ks = [k for k in knots if k <= last] + [last + 0.03]; vs = [suf[k] for k in knots if k <= last] + [0.0]
    def lift(r):
        if r >= ks[-1]: return 0.0
        for i in range(len(ks)-1):
            if ks[i] <= r <= ks[i+1]:
                t = (r-ks[i])/max(1e-9, ks[i+1]-ks[i]); return vs[i]*(1-t)+vs[i+1]*t
        return vs[0]
    dz = []
    for v, mv, r in zip(V, me.vertices, rad):
        d = lift(r); mv.co.z = v.z + d; dz.append(d)
    me.update()
    return {'hub_lift_mm': round(max(dz)*1000, 1), 'lift_to_r': round(ks[-1], 3), 'moved': sum(1 for d in dz if d > 1e-6), 'verts': len(V)}
def fix_wipers(r):
    r['wipers'] = {n: drape_wiper(n) for n in ('FUS_Wiper_L', 'FUS_Wiper_R')}

# ------------------------------------------------------------------------------------------------ toe board
def _inner_x(tree, y, z, side):
    o = Vector((side*0.45, y, z))                                            # from BL 0.45 outward (clear of the NLG bay walls)
    loc = tree.ray_cast(o, Vector((side, 0, 0)), 2.0)[0]                      # first hit = the skin's inner surface
    return None if loc is None else loc.x
def toeboard_report(name='CKPT_FootwellFwd', clr=0.0):
    o = bpy.data.objects[name]; M = o.matrix_world; t = bvh(['FUS_Fuselage']); n = 0; worst = 0.0
    for v in o.data.vertices:
        p = M @ v.co; s = 1 if p.x >= 0 else -1; xi = _inner_x(t, p.y, p.z, s)
        if xi is not None and abs(p.x) > abs(xi) - clr: n += 1; worst = max(worst, abs(p.x) - abs(xi))
    return {'beyond_inner_skin': n, 'max_mm': round(worst*1000, 1)}
def fix_toeboard(r, name='CKPT_FootwellFwd', clr=0.004):
    o = bpy.data.objects[name]; M = o.matrix_world; Mi = M.inverted(); t = bvh(['FUS_Fuselage']); k = 0; dmax = 0.0
    for v in o.data.vertices:
        p = M @ v.co; s = 1 if p.x >= 0 else -1; xi = _inner_x(t, p.y, p.z, s)
        if xi is None: continue
        lim = abs(xi) - clr
        if abs(p.x) > lim:
            q = Vector((s*lim, p.y, p.z)); dmax = max(dmax, abs(p.x)-lim); v.co = Mi @ q; k += 1
    o.data.update(); r['toeboard'] = {'moved': k, 'max_mm': round(dmax*1000, 1)}

ITEMS = {'canoes': fix_canoes, 'wipers': fix_wipers, 'toeboard': fix_toeboard}
def check(args=None):
    bpy.context.scene.frame_set(0)
    return {'canoes': canoe_report(), 'wipers': {n: wiper_clearance(n) for n in ('FUS_Wiper_L', 'FUS_Wiper_R')}, 'toeboard': toeboard_report()}
def run(args=None):
    args = args or {}; r = {'tag': TAG}
    if bpy.context.scene.frame_current != 0: bpy.context.scene.frame_set(0)
    for k in args.get('items', list(ITEMS)): ITEMS[k](r)
    return r
def run_and_check(args=None):
    r = run(args); r['check'] = check(args); return r
