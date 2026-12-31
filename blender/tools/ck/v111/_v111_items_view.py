# DO328JET v1.11 small exterior items - diagnostic renders of the exported exterior (viewer copy blender\_v110view): tail cone from
# behind / below (#11 'yellowish lenses'), ground shadow at the dorsal root with the sun from the front right (#8), belly with the gear
# up / down (MLG door).  Clips posed through the importer's (muted) NLA tracks.  Factory startup, nothing saved.
#   usage: blender -b --factory-startup --python _v111_items_view.py -- <gltf> <out_dir> <tag>
import bpy, sys, os, math, re
from mathutils import Vector, Euler
a = sys.argv[sys.argv.index('--') + 1:]; GL, OUT, TAG = a[0], a[1], a[2]; os.makedirs(OUT, exist_ok=True)
REF = Vector((0.0, 9.887, 2.50))
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
bpy.ops.import_scene.gltf(filepath=GL)
sc = bpy.context.scene
sc.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items] else 'BLENDER_EEVEE_NEXT'
sc.world = sc.world or bpy.data.worlds.new('W'); sc.world.use_nodes = True
bg = sc.world.node_tree.nodes.get('Background')
if bg: bg.inputs['Color'].default_value = (0.60, 0.64, 0.70, 1.0); bg.inputs['Strength'].default_value = 0.8
sc.view_settings.view_transform = 'AgX'
sd = bpy.data.lights.new('SUN', 'SUN'); sd.energy = 4.0; sd.angle = math.radians(0.6); sun = bpy.data.objects.new('SUN', sd); sc.collection.objects.link(sun)
cd = bpy.data.cameras.new('C'); cam = bpy.data.objects.new('C', cd); sc.collection.objects.link(cam); sc.camera = cam; cd.clip_start = 0.02; cd.clip_end = 400
TRACKS = [(o, t, t.strips[0]) for o in bpy.data.objects if o.animation_data for t in o.animation_data.nla_tracks if len(t.strips)]
CTRL = re.compile(r'^(rudder|elevator|aileron_[lr]|elev_trim_tab|wing_flex_[lr])$')
BASE = 400.0
def pose(over=None):
    over = over or {}
    for o, t, s in TRACKS:
        loc = over.get(t.name, 50.0 if CTRL.match(t.name) else 0.0)
        t.mute = False; s.mute = False; s.frame_start_ui = BASE - loc
    sc.frame_set(int(BASE)); bpy.context.view_layer.update()
# ground plane at the tyre contact plane (WL 0.56) for the shadow views
me = bpy.data.meshes.new('GND'); s_ = 60.0
me.from_pydata([(-s_, -s_, 0), (s_, -s_, 0), (s_, s_, 0), (-s_, s_, 0)], [], [(0, 1, 2, 3)])
gnd = bpy.data.objects.new('GND', me); gnd.location = (0, 0, 0.56 - 2.50); sc.collection.objects.link(gnd)
mat = bpy.data.materials.new('GNDm'); mat.use_nodes = True; mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.35, 0.35, 0.33, 1); me.materials.append(mat)
VIEWS = {   # original coords (minus REF at use): (cam, target, lens deg, (sun az, el), gear frame, ground)
    'tail_behind': ((1.2, 27.5, 2.2), (0.0, 22.2, 3.1), 30, (200, 25), 0, False),
    'tail_below': ((-1.5, 25.5, 0.6), (0.0, 22.0, 3.0), 32, (160, 35), 0, False),
    'tail_close': ((0.6, 24.2, 2.6), (0.0, 22.35, 3.12), 22, (180, 30), 0, False),
    'shadow_front_r': ((-14.0, -14.0, 9.0), (0.0, 12.0, 2.0), 40, (300, 38), 60, True),
    'shadow_top': ((0.0, 13.0, 40.0), (0.0, 13.0, 0.0), 40, (300, 38), 60, True),
    'dorsal_side_r': ((-12.0, 16.0, 4.5), (0.0, 16.5, 4.2), 30, (300, 38), 60, False),
    'belly_gear_up': ((3.5, 9.0, -6.0), (0.3, 10.2, 1.6), 40, (90, -60), 0, False),
    'belly_gear_dn': ((3.5, 9.0, -6.0), (0.3, 10.2, 1.6), 40, (90, -60), 60, False),
}
for vn, (C, T, f, (az, el), gf, gp) in VIEWS.items():
    pose({'gear_nose': gf, 'gear_left': gf, 'gear_right': gf}); gnd.hide_render = not gp
    cam.location = Vector(C) - REF; cd.type = 'PERSP'; cd.angle = math.radians(f)
    cam.rotation_euler = (Vector(T) - Vector(C)).to_track_quat('-Z', 'Y').to_euler()
    sun.rotation_euler = Euler((math.radians(90 - el), 0.0, math.radians(az + 90)), 'XYZ')
    sc.render.resolution_x, sc.render.resolution_y = 1600, 1000
    sc.render.filepath = os.path.join(OUT, '%s_%s.png' % (TAG, vn)); bpy.ops.render.render(write_still=True)
print('V111_ITEMS_DONE')
