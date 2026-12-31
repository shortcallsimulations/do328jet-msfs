# DO328JET v1.11 de-ice boots - review renders of an exported exterior (viewer copy with ../texture).  Clips posed through the importer's
# NLA tracks (the importer also leaves an ACTIVE action on some objects, e.g. door_hyd_a, which evaluates on top of the NLA and held
# DOOR_HydA_L open in the v1.11 item renders - cleared here).  Factory startup, nothing saved.
#   usage: blender -b --factory-startup --python _v111_bootview.py -- <gltf> <out_dir> <states.json>
#   states.json: {"res": [w, h], "cams": {name: [cam_xyz, target_xyz, lens_deg]}, "states": [{"id": .., "cams": [..], "clips": {clip: frame}}]}
#   coordinates: Dornier frame (BL left +, STA aft +, WL up +), metres
import bpy, sys, os, math, re, json
from mathutils import Vector, Euler
a = sys.argv[sys.argv.index('--') + 1:]; GL, OUT, SJ = a[0], a[1], a[2]; os.makedirs(OUT, exist_ok=True)
S = json.load(open(SJ))
REF = Vector((0.0, 9.887, 2.50))
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
bpy.ops.import_scene.gltf(filepath=GL)
sc = bpy.context.scene
sc.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items] else 'BLENDER_EEVEE_NEXT'
sc.world = sc.world or bpy.data.worlds.new('W'); sc.world.use_nodes = True
bg = sc.world.node_tree.nodes.get('Background')
if bg: bg.inputs['Color'].default_value = (0.55, 0.62, 0.72, 1.0); bg.inputs['Strength'].default_value = 0.9
sc.view_settings.view_transform = 'AgX'
sd = bpy.data.lights.new('SUN', 'SUN'); sd.energy = 4.5; sd.angle = math.radians(0.5); sun = bpy.data.objects.new('SUN', sd); sc.collection.objects.link(sun)
az, el = S.get('sun', [150, 30]); sun.rotation_euler = Euler((math.radians(90 - el), 0.0, math.radians(az + 90)), 'XYZ')
cd = bpy.data.cameras.new('C'); cam = bpy.data.objects.new('C', cd); sc.collection.objects.link(cam); sc.camera = cam; cd.clip_start = 0.02; cd.clip_end = 400
for o in bpy.data.objects:
    if o.animation_data and o.animation_data.action: o.animation_data.action = None
TRACKS = [(o, t, t.strips[0]) for o in bpy.data.objects if o.animation_data for t in o.animation_data.nla_tracks if len(t.strips)]
CTRL = re.compile(r'^(rudder|elevator|aileron_[lr]|elev_trim_tab|wing_flex_[lr])$')
BASE = 400.0
def pose(over):
    for o, t, s in TRACKS:
        loc = float(over.get(t.name, 50.0 if CTRL.match(t.name) else 0.0))
        t.mute = False; s.mute = False; s.frame_start_ui = BASE - loc
    sc.frame_set(int(BASE)); bpy.context.view_layer.update()
sc.render.resolution_x, sc.render.resolution_y = S.get('res', [1280, 960])
done = 0
for st in S['states']:
    pose(st.get('clips', {}))
    for cn in st['cams']:
        C, T, f = S['cams'][cn]
        cam.location = Vector(C) - REF; cd.type = 'PERSP'; cd.angle = math.radians(f)
        cam.rotation_euler = (Vector(T) - Vector(C)).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = os.path.join(OUT, '%s_%s.png' % (cn, st['id'])); bpy.ops.render.render(write_still=True); done += 1
print('BOOTVIEW_DONE', done)
