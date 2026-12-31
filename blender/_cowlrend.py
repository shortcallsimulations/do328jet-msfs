# DO328JET - check renders for cowl_anim.py (Workbench): cowls open (frame 100), oil door open with the cowl shut, closed.
# VIEWS = list of names to render (default all); writes C:\dev\do328jet\blender\_cr_cowl_<name>.png
import bpy, math, os
from mathutils import Vector
OUT = r"C:\dev\do328jet\blender"
scn = bpy.context.scene
scn.render.engine = 'BLENDER_WORKBENCH'
sh = scn.display.shading; sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'; sh.show_cavity = True; sh.cavity_type = 'WORLD'
sh.show_shadows = False; sh.show_specular_highlight = True
scn.render.resolution_x, scn.render.resolution_y, scn.render.resolution_percentage = 1400, 900, 100
cam = bpy.data.objects.get("PrevCam")
if cam is None:
    cam = bpy.data.objects.new("PrevCam", bpy.data.cameras.new("PrevCam")); scn.collection.objects.link(cam)
scn.camera = cam; cam.data.clip_start = 0.02; cam.data.clip_end = 200
def shot(name, loc, target, lens=50):
    cam.location = Vector(loc); d = Vector(target)-Vector(loc)
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = lens
    scn.render.filepath = os.path.join(OUT, "_cr_cowl_%s.png" % name); bpy.ops.render.render(write_still=True)
    return scn.render.filepath
E = 3.556
VIEWS = globals().get('VIEWS') or ['front', 'lhside', 'rhside', 'rods_fr', 'aft', 'oil', 'oil_close', 'closed']
out = {}
def cowl_mute(mute):
    for o in bpy.data.objects:
        if o.name.startswith(('NAC_CowlDoor', 'NAC_CowlRod')) and o.animation_data:
            if mute: o['_act'] = o.animation_data.action.name if o.animation_data.action else ''; o.animation_data.action = None
            elif o.get('_act'): o.animation_data.action = bpy.data.actions[o['_act']]; del o['_act']
scn.frame_set(100)
if 'front' in VIEWS: out['front'] = shot('front', (E-0.4, 2.6, 2.15), (E, 8.3, 3.15), 40)
if 'lhside' in VIEWS: out['lhside'] = shot('lhside', (E+3.2, 6.2, 2.3), (E, 8.5, 3.05), 35)
if 'rhside' in VIEWS: out['rhside'] = shot('rhside', (E-2.6, 6.4, 2.3), (E, 8.4, 3.05), 35)
if 'rods_fr' in VIEWS: out['rods_fr'] = shot('rods_fr', (E-1.2, 7.25, 2.75), (E-0.3, 7.75, 3.05), 30)
if 'aft' in VIEWS: out['aft'] = shot('aft', (E+0.3, 11.2, 2.4), (E, 8.8, 3.1), 35)
scn.frame_set(0)
if 'oil' in VIEWS or 'oil_close' in VIEWS:
    cowl_mute(True); scn.frame_set(100)
    if 'oil' in VIEWS: out['oil'] = shot('oil', (E+2.2, 7.0, 3.6), (E+0.4, 8.2, 3.25), 40)
    if 'oil_close' in VIEWS: out['oil_close'] = shot('oil_close', (E+1.1, 7.85, 3.75), (E+0.42, 8.22, 3.25), 35)
    scn.frame_set(0); cowl_mute(False); scn.frame_set(0)
if 'closed' in VIEWS: out['closed'] = shot('closed', (E+2.8, 6.0, 2.6), (E, 8.5, 2.95), 35)
scn.frame_set(0)
result = out
