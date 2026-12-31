# r5: where do two moving parts still touch (read only).  blender -b <blend> --python r5_probe.py -- <out.json> <objA> <objB> <frames,...>
import bpy, sys, json
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index('--') + 1:]; OUT, NA, NB = a[0], a[1], a[2]; FRS = [int(x) for x in a[3].split(',')]
sc = bpy.context.scene; O = bpy.data.objects; R = {}
def tw(o):
    dg = bpy.context.evaluated_depsgraph_get(); oe = o.evaluated_get(dg); me = oe.to_mesh(); M = o.matrix_world
    V = [M @ v.co for v in me.vertices]; F = [tuple(p.vertices) for p in me.polygons]; mats = [p.material_index for p in me.polygons]
    oe.to_mesh_clear(); return V, F, mats, BVHTree.FromPolygons(V, F)
for f in FRS:
    sc.frame_set(f); Va, Fa, Ma, Ba = tw(O[NA]); Vb, Fb, Mb, Bb = tw(O[NB]); pr = Ba.overlap(Bb)
    def cen(V, F, i): p = [V[k] for k in F[i]]; return [round(sum(c[j] for c in p) / len(p), 4) for j in range(3)]
    R[f] = [{'a': cen(Va, Fa, i), 'a_mat': O[NA].material_slots[Ma[i]].material.name, 'b': cen(Vb, Fb, j), 'b_mat': O[NB].material_slots[Mb[j]].material.name} for i, j in pr[:40]]
json.dump(R, open(OUT, 'w'), indent=1); print('R5_PROBE_DONE')
