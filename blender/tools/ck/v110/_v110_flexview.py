# DO328JET v1.10 wing flex review: import the TEST-exported exterior glTF (skinned wing, clips wing_flex_l / _r) into an empty scene
# and render it with every clip posed by name through the importer's NLA tracks (one track per glTF animation):
#   (the importer stashes each clip as a muted NLA track starting at frame 1: unmuted here, strips shifted so the scene frame hits
#   the wanted key)  wing_flex_l / _r -> the state's frame (50 = as modelled, 50 + 50 d / 0.40), rudder / elevator / aileron / trim tabs -> 50 (neutral),
#   everything else -> 0 (gear up, flaps / spoilers / doors / cowls shut).  Factory startup, nothing saved.
#   usage: blender -b --factory-startup --python _v110_flexview.py -- <gltf> <out_dir> <tag> <states.json> [gif.json]
import bpy, sys, os, math, json, re
from mathutils import Vector, Euler
a = sys.argv[sys.argv.index('--') + 1:]; GL, OUT, TAG, ST = a[0], a[1], a[2], a[3]; GIF = a[4] if len(a) > 4 else None
os.makedirs(OUT, exist_ok=True)
REF = Vector((0.0, 9.887, 2.50))
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
bpy.ops.import_scene.gltf(filepath=GL)
sc = bpy.context.scene
sc.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items] else 'BLENDER_EEVEE_NEXT'
sc.world = sc.world or bpy.data.worlds.new('W'); sc.world.use_nodes = True
bg = sc.world.node_tree.nodes.get('Background')
if bg: bg.inputs['Color'].default_value = (0.60, 0.64, 0.70, 1.0); bg.inputs['Strength'].default_value = 0.8
sc.view_settings.view_transform = 'AgX'
sd = bpy.data.lights.new('SUN', 'SUN'); sd.energy = 4.0; sd.angle = math.radians(1.0); sun = bpy.data.objects.new('SUN', sd); sc.collection.objects.link(sun)
cd = bpy.data.cameras.new('C'); cam = bpy.data.objects.new('C', cd); sc.collection.objects.link(cam); sc.camera = cam; cd.clip_start = 0.02; cd.clip_end = 300
TRACKS = [(o, t, t.strips[0]) for o in bpy.data.objects if o.animation_data for t in o.animation_data.nla_tracks if len(t.strips)]
print('TRACKS', len(TRACKS), sorted({t.name for o, t, s in TRACKS}))
CTRL = re.compile(r'^(rudder|elevator|aileron_[lr]|elev_trim_tab)$')
BASE = 400.0
def pose(fl, fr):
    want = {'wing_flex_l': fl, 'wing_flex_r': fr}
    for o, t, s in TRACKS:
        loc = want.get(t.name, 50.0 if CTRL.match(t.name) else 0.0)
        t.mute = False; s.mute = False                         # the importer stashes every clip as a MUTED track
        st = BASE - loc                                        # scene BASE -> action frame action_frame_start + loc (= glTF key loc)
        if hasattr(s, 'frame_start_ui'): s.frame_start_ui = st
        else: s.frame_end = st + (s.frame_end - s.frame_start); s.frame_start = st
    sc.frame_set(int(BASE)); bpy.context.view_layer.update()
VIEWS = {   # original-model coordinates (minus REF at use); ortho: (kind, cam, target, ortho scale, (sun az, el))
    'front_full': ('ortho', (0.0, -20.0, 3.55), (0.0, 0.0, 3.55), 23.0, (20, 35)),
    'front_wingL': ('ortho', (5.9, -20.0, 3.45), (5.9, 0.0, 3.45), 11.6, (20, 35)),
    'q_front_L': ('persp', (12.0, 1.0, 8.0), (4.5, 9.8, 3.6), 42, (60, 45)),
    'te_L': ('persp', (5.6, 14.6, 5.3), (6.9, 10.9, 3.9), 44, (120, 50)),          # flap / aileron junction from behind, above
}
def shoot(vn, path, transparent=False, res=(1600, 1000)):
    kind, C, T, f, (az, el) = VIEWS[vn]
    cam.location = Vector(C) - REF; cam.rotation_euler = (Vector(T) - Vector(C)).to_track_quat('-Z', 'Y').to_euler()
    if kind == 'ortho': cd.type = 'ORTHO'; cd.ortho_scale = f
    else: cd.type = 'PERSP'; cd.angle = math.radians(f)
    sun.rotation_euler = Euler((math.radians(90 - el), 0.0, math.radians(az + 90)), 'XYZ')
    sc.render.film_transparent = transparent; sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.image_settings.file_format = 'PNG' if path.endswith('.png') else 'JPEG'
    sc.render.image_settings.color_mode = 'RGBA' if (transparent and path.endswith('.png')) else 'RGB'
    if path.endswith('.jpg'): sc.render.image_settings.quality = 90
    sc.render.filepath = path; bpy.ops.render.render(write_still=True)
S = json.load(open(ST))
for st in S['states']:          # {'name', 'frame', 'views': [...]}
    pose(st['frame'], st['frame'])
    for vn in st['views']:
        res = (2000, 700) if vn == 'front_full' else ((2000, 820) if vn == 'front_wingL' else (1600, 1000))
        shoot(vn, os.path.join(OUT, '%s_%s_%s.png' % (TAG, st['name'], vn)), transparent=vn.startswith('front'), res=res)
if GIF:
    G = json.load(open(GIF))
    for i, fr in enumerate(G['frames']):
        vn = G.get('view', 'front_wingL'); tr = vn.startswith('front')
        pose(fr, fr); shoot(vn, os.path.join(OUT, '%s_gif_%03d.%s' % (TAG, i, 'png' if tr else 'jpg')), transparent=tr, res=tuple(G.get('res', (1200, 492))))
print('V110_FLEXVIEW_DONE')
