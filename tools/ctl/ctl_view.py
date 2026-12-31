# Close-ups of the flight-control parts (pedals, column boots, yoke switch parts) for the controls texture pass.  Workbench, material colours,
# cavity.  Background, read only.     blender -b <file.blend> --python ctl_view.py -- <outdir> [tag]
import bpy, sys, os, math
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; out = a[0]; TAG = a[1] if len(a) > 1 else 'cur'; os.makedirs(out, exist_ok=True)
D = bpy.data; sc = bpy.context.scene; sc.frame_set(0)
sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading
sc.render.resolution_x, sc.render.resolution_y = 1400, 1000
sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'; sh.show_object_outline = False; sh.show_cavity = True; sh.cavity_type = 'BOTH'
sh.background_type = 'VIEWPORT'; sh.background_color = (0.15, 0.16, 0.2)
for o in D.objects:
    if o.name.startswith(('CUT', 'REF_', 'BAKE_', 'COLLISION', 'PrevCam')) or 'Click' in o.name: o.hide_render = True
    if o.name.startswith(('CKPT_Seat', 'CKPT_Fleece', 'CKPT_SeatArm')): o.hide_render = True          # crew seats out of the way
cd = D.cameras.new('cv'); cam = D.objects.new('cv', cd); sc.collection.objects.link(cam); sc.camera = cam; cd.clip_start = 0.005
def ctr(names):
    pts = [D.objects[n].matrix_world @ Vector(c) for n in names for c in D.objects[n].bound_box]
    return sum(pts, Vector()) / len(pts)
def view(tag, names, off, lens):
    c = ctr(names); e = c + Vector(off); cam.location = e; cam.rotation_euler = (c - e).to_track_quat('-Z', 'Y').to_euler(); cd.lens = lens
    sc.render.filepath = os.path.join(out, '%s_%s.png' % (TAG, tag)); bpy.ops.render.render(write_still=True)
HIDE = [o for o in D.objects if o.name.startswith(('CKPT_Column', 'CKPT_Yoke', 'CKPT_YK_', 'CKPT_StickShaker', 'CKPT_ColumnBoot'))]
def look(tag, eye, tgt, lens, hide=()):
    hs = {o.name: o.hide_render for o in hide}
    for o in hide: o.hide_render = True
    e = Vector(eye); c = Vector(tgt); cam.location = e; cam.rotation_euler = (c - e).to_track_quat('-Z', 'Y').to_euler(); cd.lens = lens
    sc.render.filepath = os.path.join(out, '%s_%s.png' % (TAG, tag)); bpy.ops.render.render(write_still=True)
    for o in hide: o.hide_render = hs[o.name]
pL1 = ctr(['CKPT_Pedal_L1']); pL2 = ctr(['CKPT_Pedal_L2']); pc = (pL1 + pL2) / 2
look('pedals_L_seat', (0.48, 3.55, 2.42), tuple(pc), 30, HIDE)
look('pedals_L_seat_col', (0.48, 3.55, 2.42), tuple(pc), 30)
look('pedal_L1_q34', tuple(pL1 + Vector((0.10, 0.30, 0.10))), tuple(pL1), 45, HIDE)
look('pedal_L1_side', tuple(pL1 + Vector((0.12, 0.10, 0.02))), tuple(pL1), 50, HIDE)
look('pedal_L2_q34', tuple(pL2 + Vector((-0.10, 0.30, 0.10))), tuple(pL2), 45, HIDE)
view('boot_R', ['CKPT_ColumnBoot_R'], (0.25, 0.45, 0.30), 50)
y = D.objects['CKPT_Yoke_L']; h = y.matrix_world @ Vector((0.11, 0.02, 0.12)); e = h + y.matrix_world.to_3x3() @ Vector((0.0, 0.15, 0.02))
cam.location = e; cam.rotation_euler = (h - e).to_track_quat('-Z', 'Y').to_euler(); cd.lens = 60
sc.render.filepath = os.path.join(out, '%s_yk_switch_L.png' % TAG); bpy.ops.render.render(write_still=True)
open(os.path.join(out, 'view.done'), 'w').write('ok')
