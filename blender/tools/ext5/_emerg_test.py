
import bpy, sys, json
sys.path.insert(0, r"C:\dev\do328jet\blender\tools\ext5")
import _ext5_items as I
from mathutils import Vector
r = {}
I.move_emerg(r)
o = bpy.data.objects['LIGHT_Emergency']; me = o.data; M = o.matrix_world
isl = I._islands(me); g = {}
for v in me.vertices:
    p = M @ v.co; a = g.setdefault(isl[v.index], [[9,99,9],[-9,-99,-9],0])
    for k in range(3): a[0][k] = min(a[0][k], p[k]); a[1][k] = max(a[1][k], p[k])
    a[2] += 1
# height of each RH island above the skin at its centre
t = I.bvh(['FUS_Fuselage']); hs = []
for a in g.values():
    c = Vector([(a[0][k]+a[1][k])/2 for k in range(3)])
    if c.x > 0: continue
    S, N = I.surf(t, c.y, c.z, -1)
    hs.append({'c': [round(x,4) for x in c], 'n': a[2], 'skin_x': round(S.x,4), 'outer_x': round(a[0][0],4)})
json.dump({'r': r, 'rh': hs}, open(r"C:\dev\do328jet\blender\tools\ext5\_emerg_test.json", 'w'), indent=1)
