# read-only: per LTX face, gap to the first surface beneath + what it hits (blender -b <file> --factory-startup --python ltx_gapdiag_bg.py -- <out.json>)
import bpy, sys, json
OUT = sys.argv[sys.argv.index('--') + 1]
sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get(); low = []; n = 0
for o in bpy.data.objects:
    if o.type != 'MESH' or not o.data.materials: continue
    li = {i for i, m in enumerate(o.data.materials) if m and 'LTX' in m.name}
    if not li: continue
    M = o.matrix_world; Rm = M.to_3x3()
    for p in o.data.polygons:
        if p.material_index not in li: continue
        n += 1; c = M @ p.center; nn = (Rm @ p.normal).normalized()
        hit, loc, nor, idx, ob, _ = sc.ray_cast(dg, c - nn * 1e-6, -nn, distance=0.02)
        g = (loc - c).length * 1000 if hit else None
        if g is None or g < 0.45:
            mat = ob.data.materials[ob.data.polygons[idx].material_index].name if hit and ob.type == 'MESH' and ob.data.materials else None
            low.append([o.name, o.data.name, p.index, o.data.materials[p.material_index].name, round(g, 3) if g else None, ob.name if hit else None, mat, [round(x, 4) for x in c]])
json.dump({'faces': n, 'low': low}, open(OUT, 'w'), indent=1); print('DIAG_DONE', n, len(low))
