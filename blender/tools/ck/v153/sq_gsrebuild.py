"""sq_gsrebuild.py (BACKGROUND): v1.53 step g - the navy glareshield end faces (CKPT_GSEnd5_Face_L/R) rebuilt as ONE surface.
the author (2026-11-11): "it'd probably just be worth it to build as one surface".  The coaming r6 face was two separate triangle patches
(inboard |x| 0.47-0.562, outboard 0.562-0.645 with the rounded nose) whose edges along |x| ~0.562 did not share vertices (T-gaps up to
2.7 mm) = the vertical seam line in the sim.  Rebuilt as one structured grid with the same shape:
  - outline from the original face projected along +y (aft): per |x| column the bottom / top z (both patches together);
  - columns: 0.5 mm near the nose, 1.5 mm elsewhere; 16 rows bottom -> top;
  - y of every grid vertex by ray along y onto the original faces (nearest point where the ray misses, i.e. across the old crack);
  - smooth shading, material M_CkGlare, same object / name / transform / props (mesh data replaced).
Reports the deviation both ways (new verts -> old surface, old verts -> new surface).
usage: blender -b <in.blend> --factory-startup --python sq_gsrebuild.py -- <out.blend> <report.json>"""
import bpy, bmesh, sys, json, hashlib
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index('--') + 1:]; OUT, REP = a[0], a[1]
D = bpy.data; vl = bpy.context.view_layer
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
R = {'src': D.filepath, 'src_md5': md5(D.filepath)}
for side, sg in (('L', 1.0), ('R', -1.0)):
    o = D.objects['CKPT_GSEnd5_Face_' + side]; M = o.matrix_world; Mi = M.inverted()
    me0 = o.data
    W = np.array([tuple(M @ v.co) for v in me0.vertices])
    F = [list(p.vertices) for p in me0.polygons]
    T0 = BVHTree.FromPolygons([Vector(w) for w in W], F)
    ax = np.abs(W[:, 0])
    x0, x1 = float(ax.min()), float(ax.max())
    # columns (finer toward the nose)
    xs = list(np.arange(x0, x1 - 0.03, 0.0015)) + list(np.arange(x1 - 0.03, x1, 0.0005)) + [x1]
    xs = np.unique(np.round(np.array(xs), 6))
    # outline per column: min / max z of the vertices within half a step (wider window at the ends)
    def zrange(x):
        for wdt in (0.0008, 0.0015, 0.003, 0.006):
            m = np.abs(ax - x) < wdt
            if m.sum() >= 3: return float(W[m, 2].min()), float(W[m, 2].max())
        return None
    cols = []
    for x in xs:
        r = zrange(x)
        if r is not None and r[1] - r[0] > 0.0004: cols.append((x, r[0], r[1]))
    NR = 16
    bm = bmesh.new(); grid = []; miss = 0
    for x, zb, zt in cols:
        col = []
        for k in range(NR + 1):
            z = zb + (zt - zb) * k / NR
            p = Vector((sg * x, 0.0, z))
            hit = None
            for org, dr in ((Vector((sg * x, 3.30, z)), Vector((0, 1, 0))), (Vector((sg * x, 3.55, z)), Vector((0, -1, 0)))):
                h = T0.ray_cast(org, dr, 0.30)
                if h[0] is not None: hit = h[0]; break
            if hit is None:
                miss += 1; loc, n, i, d = T0.find_nearest(Vector((sg * x, 3.415, z)), 0.05); hit = loc
            col.append(bm.verts.new(Mi @ hit))
        grid.append(col)
    for i in range(len(grid) - 1):
        for k in range(NR):
            q = [grid[i][k], grid[i + 1][k], grid[i + 1][k + 1], grid[i][k + 1]]
            try: bm.faces.new(q if sg > 0 else q[::-1])
            except ValueError: pass
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.00002)
    bm.normal_update()
    # face aft (+y) like the original
    flip = sum(1 for f in bm.faces if (M.to_3x3() @ f.normal).y < 0) > len(bm.faces) / 2
    if flip:
        for f in bm.faces: f.normal_flip()
    me = D.meshes.new(me0.name + '_v153'); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    for s in o.material_slots:
        me.materials.append(s.material)
    if me0.uv_layers:
        uv = me.uv_layers.new(name=me0.uv_layers[0].name)
        for l in me.loops:
            co = M @ me.vertices[l.vertex_index].co; uv.data[l.index].uv = (co.x * 2.0, co.z * 2.0)
    o.data = me
    # deviation both ways
    Wn = [M @ v.co for v in me.vertices]; Tn = BVHTree.FromPolygons(Wn, [list(p.vertices) for p in me.polygons])
    d_new = [T0.find_nearest(w, 0.05)[3] or 0 for w in Wn]
    d_old = [Tn.find_nearest(Vector(w), 0.05)[3] or 0.05 for w in W]
    o['detail_v153g'] = 'v1.53 (2026-11-11) step g: rebuilt as one surface (structured grid on the coaming r6 shape; old seam at |x| 0.562 gone)'
    R[side] = {'cols': len(cols), 'faces': len(me.polygons), 'verts': len(me.vertices), 'ray_miss': miss, 'flipped': flip,
               'new_to_old_mm_max': round(max(d_new) * 1000, 2), 'old_to_new_mm_p50_p99_max': [round(float(np.percentile(d_old, q)) * 1000, 2) for q in (50, 99)] + [round(max(d_old) * 1000, 2)],
               'x_range': [round(x0, 4), round(x1, 4)]}
vl.update()
bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True); R['out_md5'] = md5(OUT)
json.dump(R, open(REP, 'w'), indent=1); print('SQ_GSREBUILD', json.dumps(R))
