# crew-eye views of the PFD top-outboard corners (background, nothing saved). args: OUT
import bpy, math, os, sys
from mathutils import Vector
OUT = sys.argv[sys.argv.index('--') + 1]; os.makedirs(OUT, exist_ok=True)
D = bpy.data; sc = bpy.context.scene; rd = sc.render; sh = sc.display.shading
for o in D.objects:
    if o.type == 'MESH' and (o.name.startswith(('CUT', 'GLASS_', 'LIVE_', 'BAKE_', 'REF_', 'CAB_')) or o.name.endswith('_Glass') or o.name.startswith(('CKPT_Seat', 'CKPT_Observer', 'CKPT_EFB'))):
        o.hide_render = True
for nm in ('CKPT_DU_PFD_L_Bezel', 'CKPT_DU_PFD_R_Bezel'):
    D.objects[nm].color = (1.0, 0.25, 0.1, 1)
rd.engine = 'BLENDER_WORKBENCH'; sh.light = 'STUDIO'; sh.color_type = 'OBJECT'; sh.show_backface_culling = True; sh.show_cavity = True
for o in D.objects:
    if o.type == 'MESH' and not o.name.startswith('CKPT_DU_PFD'): o.color = (0.55, 0.58, 0.62, 1)
rd.resolution_x, rd.resolution_y, rd.resolution_percentage = 1200, 900, 100
cd = D.cameras.new('_c'); cam = D.objects.new('_c', cd); sc.collection.objects.link(cam); sc.camera = cam; cd.clip_start = 0.01
B = D.objects['CKPT_DU_PFD_L_Bezel']; M = B.matrix_world
cL = M @ Vector((-0.082, 0.108, 0.0)); BR = D.objects['CKPT_DU_PFD_R_Bezel']; cR = BR.matrix_world @ Vector((0.082, 0.108, 0.0))
eyes = {'capt': Vector((0.436, 4.15, 3.163 + 0.048)), 'fo': Vector((-0.436, 4.15, 3.163 + 0.048))}
for tag, eye, c in (('L_from_capt', eyes['capt'], cL), ('L_from_capt_lean', eyes['capt'] + Vector((0.12, -0.25, -0.05)), cL), ('R_from_fo', eyes['fo'], cR), ('L_from_fo', eyes['fo'], cL)):
    cam.location = eye; cam.rotation_mode = 'QUATERNION'; cam.rotation_quaternion = (c - eye).to_track_quat('-Z', 'Y'); cd.angle = math.radians(14)
    rd.filepath = os.path.join(OUT, tag + '.png'); bpy.ops.render.render(write_still=True)
print('DUCORNER_DONE', [round(x, 4) for x in cL], [round(x, 4) for x in cR])
