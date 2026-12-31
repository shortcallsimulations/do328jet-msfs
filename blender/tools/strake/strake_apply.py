# DO328JET v0.82 (2026-10-18) - ventral strakes from the D-BADC landing photo (JetPhotos, local reference only): 56 deg below horizontal
# (was 30), span scaled k = sin30/sin56 = 0.603 in the plate plane (0.589 -> 0.355 m), same 0.288 m depth below the root, so the side view is
# unchanged.  Data: strake_v56.json = world vertex positions (R / L, vertex order of EMP_VentralStrake_R / _L), built on the cloud by rotating
# about the root axis ax (0.043, 0.973, 0.226) through (+-0.323, 19.344, 2.38).  Sets the vertices; does not save.
import bpy, json, os
from mathutils import Vector
J = json.load(open(os.path.join(r"C:\dev\do328jet\blender\tools\strake", "strake_v56.json")))
result = {}
for s in ('R', 'L'):
    o = bpy.data.objects['EMP_VentralStrake_' + s]; me = o.data; Mi = o.matrix_world.inverted()
    assert len(me.vertices) == len(J[s]), (s, len(me.vertices), len(J[s]))
    for v, p in zip(me.vertices, J[s]): v.co = Mi @ Vector(p)
    me.update(); o['strake_v082'] = 'theta %.1f k %.4f (D-BADC landing photo)' % (J['th'], J['k']); result[s] = len(me.vertices)
