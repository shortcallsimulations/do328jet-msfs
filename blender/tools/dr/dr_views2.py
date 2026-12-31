# Door-area pass r2: stowed-rail review renders (read-only, background).  blender -b <blend> --python dr_views2.py -- <out_dir>
#   rail_aisle (as r1), rail_aft (aft rail from the aisle), rails_both (both rails / arms from inboard), arm_fwd / arm_aft close-ups
import bpy, sys, os, math
from mathutils import Vector
OUT = sys.argv[sys.argv.index('--') + 1:][0]; os.makedirs(OUT, exist_ok=True)
D = bpy.data; sc = bpy.context.scene; sc.frame_set(0)
sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading; sh.light = 'STUDIO'; sh.show_cavity = True; sh.cavity_type = 'BOTH'; sh.show_shadows = False
sh.color_type = 'MATERIAL'; sc.display.render_aa = '8'; sc.render.resolution_percentage = 100
tmp = D.materials.new('TMP_RailSim'); tmp.diffuse_color = (0.58, 0.58, 0.57, 1.0)
for n in ('DOOR_MainRailsStowed_L', 'DOOR_MainRails_L'):
    for s_ in D.objects[n].material_slots:
        if s_.material and s_.material.name in ('M_Chrome', 'M_Alu'): s_.material = tmp
for o in D.objects:
    if o.name.startswith(('COLLISION_', 'REF_', 'INT_EnvOccluder')): o.hide_render = True
cd = D.cameras.new('RV'); cam = D.objects.new('RV', cd); sc.collection.objects.link(cam); sc.camera = cam; cd.clip_start = 0.01; cd.clip_end = 60
def shot(name, eye, tgt, lens, w=1400, h=1400):
    cam.rotation_mode = 'XYZ'; cam.location = Vector(eye); cam.rotation_euler = (Vector(tgt) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
    cd.sensor_fit = 'HORIZONTAL'; cd.sensor_width = 36; cd.lens = lens
    sc.render.resolution_x, sc.render.resolution_y = w, h; sc.render.filepath = os.path.join(OUT, name + '.png'); bpy.ops.render.render(write_still=True)
shot('rail_aisle', (0.02, 5.95, 2.62), (0.62, 5.25, 2.55), 24)
shot('rail_aft', (0.02, 5.01, 2.62), (0.62, 5.71, 2.55), 24)
shot('rails_both', (-0.35, 5.48, 2.55), (0.70, 5.48, 2.40), 18, 1600, 1200)
shot('arm_fwd', (0.30, 5.62, 2.20), (0.72, 5.25, 2.12), 30)
shot('arm_aft', (0.30, 5.34, 2.20), (0.72, 5.71, 2.12), 30)
print('DR_VIEWS2_DONE')
