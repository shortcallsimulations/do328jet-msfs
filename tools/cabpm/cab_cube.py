# Cabin photo pass: render the main model as a 6-face cube from a pano position (Kolor face order 0 front / 1 right / 2 back / 3 left /
# 4 up / 5 down), Workbench (material colours, cavity, outlines) - for private side-by-side with the jet-pano D-CIRJ faces.
#   blender -b <main> --python cab_cube.py -- <out dir> <x> <y> <z> <yaw deg> <pitch deg> <roll deg> <res> [faces e.g. 0123]
import bpy, sys, math, os
from mathutils import Euler, Matrix
a = sys.argv[sys.argv.index('--') + 1:]
OUT = a[0]; X, Y, Z = map(float, a[1:4]); EUL = a[4].startswith('E:')
if EUL: E0 = tuple(map(float, a[4][2:].split(','))); YAW = PIT = ROL = 0.0      # r2: face-0 camera as a Blender XYZ euler (solved pano cameras, proj.py)
else: YAW, PIT, ROL = map(float, a[4:7])
RES = int(a[7]); FACES = a[8] if len(a) > 8 else '012345'
os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene; sc.frame_set(0)
for o in bpy.data.objects:                               # hide the exterior skin pieces that are not cabin / cockpit interior
    if o.type == 'MESH' and any(c.name.startswith(('EXT_Fuselage', 'EXT_Wing', 'EXT_Engine', 'EXT_Tail', 'EXT_Gear')) for c in o.users_collection): o.hide_render = True
cd = bpy.data.cameras.new('PM_Cube'); cd.type = 'PERSP'; cd.sensor_fit = 'HORIZONTAL'; cd.angle = math.radians(90); cd.clip_start = 0.02; cd.clip_end = 60
cam = bpy.data.objects.new('PM_Cube', cd); sc.collection.objects.link(cam); sc.camera = cam
sc.render.engine = 'BLENDER_WORKBENCH'; sc.render.resolution_x = sc.render.resolution_y = RES; sc.render.resolution_percentage = 100
sh = sc.display.shading; sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'; sh.show_cavity = True; sh.cavity_type = 'BOTH'; sh.show_object_outline = True; sh.show_shadows = False
sc.display.render_aa = '8'
# camera looks along its -Z; base view (face 0) = forward = -Y (STA decreasing), up +Z
base = Matrix.Rotation(math.radians(90), 4, 'X')                      # -Z -> -Y? rotate: camera -Z (0,0,-1) -> (0,-1,0)? check below
def look(d, up):
    import mathutils
    d = mathutils.Vector(d).normalized(); up = mathutils.Vector(up)
    z = -d; x = up.cross(z).normalized(); y = z.cross(x)
    return Matrix((x, y, z)).transposed().to_4x4()
F = {0: ((0, -1, 0), (0, 0, 1)), 1: ((-1, 0, 0), (0, 0, 1)), 2: ((0, 1, 0), (0, 0, 1)), 3: ((1, 0, 0), (0, 0, 1)), 4: ((0, 0, 1), (0, 1, 0)), 5: ((0, 0, -1), (0, -1, 0))}
Roff = (Matrix.Rotation(math.radians(YAW), 4, 'Z') @ Matrix.Rotation(math.radians(PIT), 4, 'X') @ Matrix.Rotation(math.radians(ROL), 4, 'Y'))
for k in FACES:
    k = int(k); d, up = F[k]
    if EUL:
        LR = {0: Matrix.Identity(4), 1: Matrix.Rotation(math.radians(-90), 4, 'Y'), 2: Matrix.Rotation(math.radians(180), 4, 'Y'), 3: Matrix.Rotation(math.radians(90), 4, 'Y'),
              4: Matrix.Rotation(math.radians(90), 4, 'X'), 5: Matrix.Rotation(math.radians(-90), 4, 'X')}[k]
        cam.matrix_world = Matrix.Translation((X, Y, Z)) @ Euler(E0, 'XYZ').to_matrix().to_4x4() @ LR
    else:
            cam.matrix_world = Matrix.Translation((X, Y, Z)) @ Roff @ look(d, up)
    sc.render.filepath = os.path.join(OUT, 'r%d.png' % k); bpy.ops.render.render(write_still=True)
print('CAB_CUBE_DONE')
