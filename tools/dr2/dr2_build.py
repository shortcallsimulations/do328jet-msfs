# DO328JET main-door surround r1 (2026-11-18, the author: "For the door" + photos IMG_9502-9507 - reference only).
# Found (door export + section renders, frame 0 / 100): the side jambs of the entrance door have NO lining between the skin and the cabin
# liner - FUS_DoorFrameMain_L keeps white lining only in the bottom corners (WL < 1.92) and the header (WL > 3.15); its sides went with
# 'jamb_trim_r1' (2026-11-16: linings cut at the CAB_Liner surface).  From outside the open door you see the 2 cm skin rim, then a
# ~9 cm dark cavity with the 6 alu stops per side floating in it, then the liner's edge.  The photos show a deep white jamb lining
# carrying the stops.
# r1 = NEW object FUS_DoorJambMain_L (EXT_Fuselage; nothing frozen touched): a white lining on each side jamb, in the jamb plane just
# behind the existing lining / stop face (aft STA 5.8665, fwd 5.0935; the corner pieces + stops face at 5.865 / 5.095 stay in front),
# from 4 mm inside the skin shell to 4 mm inside the liner shell (sampled every 1 cm of WL by ray casts along BL), facing the opening.
# M_StairWhite with the jamb-lining UV spot (0.1361, 0.1298) of the FUSELAGE set (as FUS_DoorSillMain_L) -> must join texsets FUSELAGE.
# Checks: every other object unchanged (fingerprints); the door + stairs + rails never closer than 2 mm to the lining over frames 0-100.
#   blender -b <main> --python dr2_build.py -- <out.blend> <report.json>
import bpy, bmesh, sys, os, json, hashlib, time, traceback
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index('--') + 1:]; OUT, REP = a[0], a[1]
R = {'main': bpy.data.filepath, 't0': time.strftime('%Y-%m-%d %H:%M:%S'), 'problems': [], 'rev': 'r1'}
UVW = (0.1361, 0.1298)
JAMBS = {'aft': (5.8665, -1.0), 'fwd': (5.0935, 1.0)}          # plane STA, normal (along +STA) facing the opening
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 22), b''): h.update(ch)
    return h.hexdigest()
def fp(ob):
    if ob.type != 'MESH': return None
    m = ob.data; c = np.zeros(len(m.vertices) * 3, np.float32); m.vertices.foreach_get('co', c)
    h = hashlib.md5(c.tobytes() + np.array(ob.matrix_world, np.float32).tobytes() + np.array([len(m.polygons)], np.int64).tobytes())
    for l in m.uv_layers:
        u = np.zeros(len(m.loops) * 2, np.float32); l.data.foreach_get('uv', u); h.update(u.tobytes())
    return h.hexdigest()[:12]
try:
    R['main_md5'] = md5(bpy.data.filepath)
    sc = bpy.context.scene; sc.frame_set(0); dg = bpy.context.evaluated_depsgraph_get()
    before = {o.name: fp(o) for o in bpy.data.objects}
    def bvh(name):
        o = bpy.data.objects[name]; ev = o.evaluated_get(dg); me = ev.to_mesh(); bm = bmesh.new(); bm.from_mesh(me); bm.transform(o.matrix_world)
        t = BVHTree.FromBMesh(bm); bm.free(); ev.to_mesh_clear(); return t
    skin = bvh('FUS_Fuselage'); liner = bvh('CAB_Liner')
    def hits(tree, s, z, x0=1.60, x1=0.40):
        out = []; p = Vector((x0, s, z)); d = Vector((-1, 0, 0))
        while True:
            h = tree.ray_cast(p, d, p.x - x1)
            if h[0] is None: break
            out.append(h[0].x); p = Vector((h[0].x - 1e-4, s, z))
        return out
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UV_TEX')
    for side, (s, ny) in JAMBS.items():
        rows = []
        for z in np.arange(1.745, 3.425, 0.01):
            hs = hits(skin, s, float(z)); hl = hits(liner, s, float(z))
            if len(hs) < 2 or len(hl) < 1: continue
            x_si = hs[1]                                     # skin inner surface (outer = hs[0])
            x_lo = max([x for x in hl if x < x_si - 0.005], default=None)   # liner outer surface, the first liner face inboard of the skin
            if x_lo is None or x_si - x_lo < 0.006: continue
            rows.append((float(z), hs[0], x_si, x_lo))
        if len(rows) < 10: R['problems'].append('%s jamb: only %d sample rows' % (side, len(rows))); continue
        # keep the longest run of consecutive 1-cm rows
        runs = [[rows[0]]]
        for r in rows[1:]:
            if abs(r[0] - runs[-1][-1][0] - 0.01) < 1e-4: runs[-1].append(r)
            else: runs.append([r])
        run = max(runs, key=len)
        vo = [bm.verts.new((r[2] + 0.004, s, r[0])) for r in run]          # 4 mm into the skin shell
        vi = [bm.verts.new((r[3] - 0.004, s, r[0])) for r in run]          # 4 mm into the liner shell
        for k in range(len(run) - 1):
            q = (vo[k], vi[k], vi[k + 1], vo[k + 1])
            f = bm.faces.new(q)
            f.normal_update()
            if f.normal.y * ny < 0: f.normal_flip()
            for l in f.loops: l[uvl].uv = UVW
        dep = np.array([r[1] - r[3] for r in run]); lin = np.array([r[2] - r[3] for r in run])
        R[side] = {'sta': s, 'wl': [run[0][0], run[-1][0]], 'rows': len(run), 'runs': [[r[0][0], r[-1][0], len(r)] for r in runs],
                   'depth_skin_outer_to_liner_mm': [round(dep.min() * 1000, 1), round(float(np.median(dep)) * 1000, 1), round(dep.max() * 1000, 1)],
                   'lining_width_mm': [round(lin.min() * 1000, 1), round(float(np.median(lin)) * 1000, 1), round(lin.max() * 1000, 1)],
                   'sample': [[round(v, 4) for v in r] for r in run[::20]]}
    me = bpy.data.meshes.new('FUS_DoorJambMain_L'); bm.normal_update(); bm.to_mesh(me); bm.free()
    mat = bpy.data.materials['M_StairWhite']; me.materials.append(mat)
    ob = bpy.data.objects.new('FUS_DoorJambMain_L', me); bpy.data.collections['EXT_Fuselage'].objects.link(ob)
    for p in me.polygons: p.use_smooth = False
    ob['tag'] = 'dr2_r1'
    ob['detail'] = ('Entrance door side-jamb lining (dr2 r1 2026-11-18, the author\'s door photos): white lining in the jamb plane (aft STA 5.8665 / fwd '
                    '5.0935, just behind the stop face) from 4 mm inside the skin shell to 4 mm inside the liner shell, every 1 cm of WL; replaces the '
                    'side linings lost with FUS_DoorFrameMain_L jamb_trim_r1.  M_StairWhite, UV = the jamb-lining spot 0.1361 / 0.1298 (FUSELAGE set).')
    R['faces'] = len(me.polygons)
    # ---- clearance: door parts over the whole door animation vs the lining planes (within the lining's WL / BL extent)
    movers = [o for o in bpy.data.objects if o.type == 'MESH' and (o.name.startswith('DOOR_Main') or o.name in ('DOOR_Main_L',))]
    worst = {}
    ext = {}
    for side, (s, ny) in JAMBS.items():
        if side in R: ext[side] = (R[side]['wl'], s)
    co_l = np.array([v.co[:] for v in me.vertices])
    bl_lo, bl_hi = co_l[:, 0].min(), co_l[:, 0].max()
    for fr in range(0, 101, 2):
        sc.frame_set(fr); dg = bpy.context.evaluated_depsgraph_get()
        for o in movers:
            ev = o.evaluated_get(dg); m2 = ev.to_mesh()
            if m2 is None: continue
            c = np.zeros(len(m2.vertices) * 3, np.float32); m2.vertices.foreach_get('co', c); c = c.reshape(-1, 3).astype(np.float64)
            M = np.array(ev.matrix_world); W = c @ M[:3, :3].T + M[:3, 3]; ev.to_mesh_clear()
            for side, (wl, s) in ext.items():
                ins = (W[:, 2] > wl[0]) & (W[:, 2] < wl[1]) & (W[:, 0] > bl_lo) & (W[:, 0] < bl_hi)
                if not ins.any(): continue
                gap = (s - W[ins, 1]) if side == 'aft' else (W[ins, 1] - s)      # > 0 = on the opening side
                g = float(gap.min()); key = side + ':' + o.name
                if key not in worst or g < worst[key][0]: worst[key] = (round(g * 1000, 2), fr)
    sc.frame_set(0)
    R['clearance_mm'] = {k: v for k, v in sorted(worst.items(), key=lambda kv: kv[1][0])}
    bad = {k: v for k, v in worst.items() if v[0] < 2.0}
    if bad: R['problems'].append('door parts closer than 2 mm to the lining: %s' % bad)
    after = {o.name: fp(o) for o in bpy.data.objects}
    changed = [n for n in before if before[n] != after.get(n)]; new = [n for n in after if n not in before]
    R['objects_changed'] = changed; R['objects_new'] = new
    if changed: R['problems'].append('existing objects changed: %s' % changed[:10])
    bpy.ops.wm.save_as_mainfile(filepath=OUT, copy=True, compress=True, relative_remap=False)
    R['out_md5'] = md5(OUT); R['ok'] = not R['problems']
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-3000:]
json.dump(R, open(REP, 'w'), indent=1); print('DR2_BUILD', R.get('ok'))
