# straight-on ortho renders of DU bezels (background, nothing saved). args: OUT
import bpy, math, os, sys
from mathutils import Vector, Matrix
OUT = sys.argv[sys.argv.index('--') + 1]; os.makedirs(OUT, exist_ok=True)
D = bpy.data; sc = bpy.context.scene; rd = sc.render; sh = sc.display.shading
rd.engine = 'BLENDER_WORKBENCH'; sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'; sh.show_backface_culling = True; sh.show_object_outline = False
sh.show_cavity = True; sh.cavity_type = 'WORLD'
rd.resolution_x, rd.resolution_y, rd.resolution_percentage = 1000, 1240, 100
cd = D.cameras.new('_f'); cam = D.objects.new('_f', cd); sc.collection.objects.link(cam); sc.camera = cam; cd.type = 'ORTHO'; cd.ortho_scale = 0.25; cd.clip_start = 0.01
for nm in ('CKPT_DU_PFD_L_Bezel', 'CKPT_DU_MFD_L_Bezel', 'CKPT_DU_PFD_R_Bezel'):
    B = D.objects[nm]; M = B.matrix_world
    zmax = max(v.co.z for v in B.data.vertices)
    c = M @ Vector((0, 0, zmax)); n = (M.to_3x3() @ Vector((0, 0, 1))).normalized(); up = (M.to_3x3() @ Vector((0, 1, 0))).normalized()
    cam.location = c + n * 0.3
    xa = up.cross(n).normalized(); R = Matrix((xa, up, n)).transposed()
    cam.rotation_mode = 'QUATERNION'; cam.rotation_quaternion = R.to_quaternion()
    rd.filepath = os.path.join(OUT, nm + '_front.png'); bpy.ops.render.render(write_still=True)
    # oblique from above-outboard at the top outboard corner
    side = -1 if 'PFD_L' in nm else 1
print('DUFRONT_DONE')
