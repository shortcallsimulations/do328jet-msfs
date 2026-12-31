# DO328JET LTX lettering quads: lift off the surface beneath (squawk 2026-10-22, the author: "new textured text flickers in the sim. Worse than it
# was before").  The LTX quads (v0.92 / v0.93) sit 0.02-0.06 mm above the panel face (the old glyph plane) -> z-fighting in the sim.
# Every connected island of LTX faces (materials with 'LTX' in the name) is moved along its normal so the gap to the first surface
# beneath (scene ray cast from the face centres) is LIFT.  Mesh datablocks handled once (shared meshes); vertices shared with non-LTX
# faces -> island skipped and reported.  Nothing else changes.
# usage: blender -b <main.blend> --factory-startup --python ltx_lift_bg.py -- <out.blend> [lift_mm=0.5]
import bpy, sys, os, json, hashlib, traceback
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; OUT = a[0]; LIFT = (float(a[1]) if len(a) > 1 else 0.5) / 1000.0
D = bpy.data; R = {'lift_mm': LIFT * 1000, 'meshes': {}, 'skipped': [], 'warn': []}
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
def gaps(sc, dg, o, faces):
    M = o.matrix_world; Rm = M.to_3x3(); out = []
    for p in faces:
        c = M @ p.center; n = (Rm @ p.normal).normalized()
        hit, loc, nor, idx, ob, _ = sc.ray_cast(dg, c - n * 1e-6, -n, distance=0.02)
        out.append(((loc - c).length if hit else None, n, ob.name if hit else None))
    return out
try:
    R['base_md5'] = md5(D.filepath)
    sc = bpy.context.scene
    def make_plan():
        dg = bpy.context.evaluated_depsgraph_get(); plan = []; seen = set()
        for o in D.objects:
            if o.type != 'MESH' or not o.data.materials or o.data.name in seen: continue
            li = {i for i, m in enumerate(o.data.materials) if m and 'LTX' in m.name}
            if not li: continue
            seen.add(o.data.name); me = o.data
            ltx = [p for p in me.polygons if p.material_index in li]; other_v = set()
            for p in me.polygons:
                if p.material_index not in li: other_v.update(p.vertices)
            par = {}
            def f_(x):
                while par.setdefault(x, x) != x: par[x] = par[par[x]]; x = par[x]
                return x
            for p in ltx:
                vs = list(p.vertices)
                for v in vs[1:]: par[f_(v)] = f_(vs[0])
                f_(vs[0])
            isl = {}
            for p in ltx: isl.setdefault(f_(p.vertices[0]), []).append(p)
            G = dict(zip([p.index for p in ltx], gaps(sc, dg, o, ltx)))
            for k, fs in isl.items():
                vs = sorted({v for p in fs for v in p.vertices})
                if any(v in other_v for v in vs): R['skipped'].append([o.name, len(fs), 'shares vertices with non-LTX faces']); continue
                gs = [G[p.index] for p in fs]
                if any(g[0] is None for g in gs): R['skipped'].append([o.name, len(fs), 'no surface beneath']); continue
                n = sum((g[1] for g in gs), Vector()).normalized(); gap = min(g[0] for g in gs)
                plan.append((o, me, vs, n, gap))
        return plan
    R['passes'] = []
    for it in range(4):                                  # repeat: a quad over another LTX quad (lit twins) needs a second pass
        plan = make_plan(); moved = 0
        for o, me, vs, n, gap in plan:
            d = LIFT - gap
            if d <= 1e-6: continue
            dl = o.matrix_world.inverted().to_3x3() @ (n * d); moved += 1
            for v in vs: me.vertices[v].co += dl
            m = R['meshes'].setdefault(me.name, {'obj': o.name, 'islands': 0, 'gap_before_mm': [9, 0]})
            m['islands'] += 1; m['gap_before_mm'] = [round(min(m['gap_before_mm'][0], gap * 1000), 3), round(max(m['gap_before_mm'][1], gap * 1000), 3)]
        for me in {p[1] for p in plan}: me.update()
        bpy.context.view_layer.update(); R['passes'].append(moved)
        if moved == 0: break
    plan = make_plan(); dg = bpy.context.evaluated_depsgraph_get()
    after = [g for (o, me, vs, n, g) in plan]
    R['islands'] = len(plan); R['gap_after_mm'] = [round(min(after) * 1000, 3), round(max(after) * 1000, 3)] if after else None
    for o in D.objects:
        if o.type == 'MESH' and o.data.name in R['meshes']: o['ltx_lift_mm'] = LIFT * 1000
    if os.path.normcase(os.path.dirname(OUT)) == os.path.normcase(os.path.dirname(D.filepath)) or 'review' in OUT.lower():
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=OUT); R['new_md5'] = md5(OUT); R['ok'] = True
    else: raise RuntimeError('out must sit next to the main file or under a review folder')
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-3000:]
json.dump(R, open(OUT + '.json', 'w'), indent=1); print('LTX_LIFT_DONE', R.get('ok'), R.get('err', '')[-300:])
