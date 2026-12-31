# DO328JET yoke pass - render the columns + yokes alone (alpha mask, Workbench) from the solved 'ultra high qualiry cockpit.jpg' camera
# (tools/uhq/camA4_half.json, pinhole; the photo's k1 is applied in tools/yoke/yoke_overlay.py).  exec() with optional OUTNAME.
import bpy, json, os
from mathutils import Vector, Matrix
OUT = r"C:\dev\do328jet_model\previews"
scn = bpy.context.scene; cam = bpy.data.objects.get("PrevCam")
if cam is None:
    cam = bpy.data.objects.new("PrevCam", bpy.data.cameras.new("PrevCam")); scn.collection.objects.link(cam)
cam0 = scn.camera; scn.camera = cam; eng0 = scn.render.engine; scn.render.engine = 'BLENDER_WORKBENCH'
keep = set()
for tag in 'LR':
    o = bpy.data.objects['CKPT_Column_'+tag]; keep.add(o.name); keep |= {c.name for c in o.children_recursive}
hidden = []
for o in scn.objects:
    if o.name not in keep and not o.hide_render: o.hide_render = True; hidden.append(o.name)
ft = scn.render.film_transparent; scn.render.film_transparent = True
J = json.load(open(r'C:\dev\do328jet\blender\tools\uhq\camA4_half.json')); R = J['R']; C = J['C']; f = J['f']; W, H = J['W'], J['H']; pp = J['pp']
M = Matrix((Vector(R[0]), -Vector(R[1]), -Vector(R[2]))).transposed()
cam.data.type = 'PERSP'; cam.data.sensor_fit = 'HORIZONTAL'; cam.data.sensor_width = 36.0; cam.data.lens = f*36.0/W
cam.data.shift_x = -(pp[0]-W/2)/W; cam.data.shift_y = (pp[1]-H/2)/W; cam.data.clip_start = 0.02; cam.data.clip_end = 100
cam.matrix_world = Matrix.Translation(Vector(C)) @ M.to_4x4()
scn.render.resolution_x, scn.render.resolution_y = W, H; scn.render.resolution_percentage = 100
scn.render.filepath = os.path.join(OUT, globals().get('OUTNAME', 'yk3_camA4_mask')+".png"); bpy.ops.render.render(write_still=True)
for n in hidden: scn.objects[n].hide_render = False
scn.render.film_transparent = ft; scn.camera = cam0; scn.render.engine = eng0
result = {'mask': scn.render.filepath}
