# list where the cabin liner is still seen from outside below / around the door (frame 0) + the liner's local geometry there
import bpy, sys, json, numpy as np
from mathutils import Vector
OUT = sys.argv[sys.argv.index('--') + 1]
sc = bpy.context.scene; sc.frame_set(0); dg = bpy.context.evaluated_depsgraph_get()
hits = []
for y in np.arange(4.95, 6.06, 0.0025):
    for z in np.arange(1.66, 1.76, 0.00125):
        hit, loc, nor, idx, ob, mat = sc.ray_cast(dg, Vector((3.0, y, z)), Vector((-1, 0, 0)))
        if hit and ob.name.startswith('CAB_'): hits.append((round(y, 4), round(z, 5), round(loc.x, 4), ob.name))
# what is behind each liner hit (second surface), to see what would show if the liner went further in
beh = []
for y, z, x, n in hits[::5]:
    hit, loc, nor, idx, ob, mat = sc.ray_cast(dg, Vector((x - 0.0005, y, z)), Vector((-1, 0, 0)))
    beh.append((y, z, ob.name if hit else '-', round(loc.x, 4) if hit else None))
json.dump({'hits': hits, 'behind': beh}, open(OUT, 'w'))
print('DIAG_DONE', len(hits))
