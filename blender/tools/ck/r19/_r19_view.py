# DO328JET r19 review renders of an exported exterior (viewer copy with ../texture).  Like _v111_bootview.py (clears the importer's
# active actions, poses clips through the NLA) plus per-view object filters and a reference plane.
#   usage: blender -b --factory-startup --python _r19_view.py -- <gltf> <out_dir> <tag> <views.json>
#   views.json: {"res": [w, h], "views": {name: {"cam": [x,y,z], "tgt": [x,y,z], "lens": deg, "clips": {..}, "sun": [az, el],
#                "only": regex (keep matching mesh objects), "hide": regex, "plane_wl": WL, "ortho": scale}}}   (Dornier frame, metres)
import bpy, sys, os, math, re, json
from mathutils import Vector, Euler
a = sys.argv[sys.argv.index('--') + 1:]; GL, OUT, TAG, VJ = a[0], a[1], a[2], a[3]; os.makedirs(OUT, exist_ok=True)
S = json.load(open(VJ)); REF = Vector((0.0, 9.887, 2.50))
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
bpy.ops.import_scene.gltf(filepath=GL)
sc = bpy.context.scene
sc.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items] else 'BLENDER_EEVEE_NEXT'
sc.world = sc.world or bpy.data.worlds.new('W'); sc.world.use_nodes = True
bg = sc.world.node_tree.nodes.get('Background')
if bg: bg.inputs['Color'].default_value = (0.55, 0.62, 0.72, 1.0); bg.inputs['Strength'].default_value = 0.9
sc.view_settings.view_transform = 'AgX'
sd = bpy.data.lights.new('SUN', 'SUN'); sd.energy = 4.5; sd.angle = math.radians(0.5); sun = bpy.data.objects.new('SUN', sd); sc.collection.objects.link(sun)
cd = bpy.data.cameras.new('C'); cam = bpy.data.objects.new('C', cd); sc.collection.objects.link(cam); sc.camera = cam; cd.clip_start = 0.01; cd.clip_end = 400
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
me = bpy.data.meshes.new('PL'); s_ = 1.5
me.from_pydata([(-s_, -s_, 0), (s_, -s_, 0), (s_, s_, 0), (-s_, s_, 0)], [], [(0, 1, 2, 3)])
pl = bpy.data.objects.new('REFPLANE', me); sc.collection.objects.link(pl)
pm = bpy.data.materials.new('PLm'); pm.use_nodes = True; bs = pm.node_tree.nodes['Principled BSDF']
bs.inputs['Base Color'].default_value = (0.9, 0.2, 0.1, 1); bs.inputs['Alpha'].default_value = 0.35
try: pm.surface_render_method = 'BLENDED'
except Exception: pass
me.materials.append(pm)
MESHES = [o for o in bpy.data.objects if o.type == 'MESH' and o is not pl]
sc.render.resolution_x, sc.render.resolution_y = S.get('res', [1280, 960]); n = 0
for vn, v in S['views'].items():
    pose(v.get('clips', {}))
    only = re.compile(v['only']) if v.get('only') else None; hide = re.compile(v['hide']) if v.get('hide') else None
    for o in MESHES: o.hide_render = bool((only and not only.search(o.name)) or (hide and hide.search(o.name)))
    pl.hide_render = 'plane_wl' not in v
    if 'plane_wl' in v: pl.location = Vector((v.get('plane_bl', 0.0), v.get('plane_sta', 3.0), v['plane_wl'])) - REF
    az, el = v.get('sun', [150, 30]); sun.rotation_euler = Euler((math.radians(90 - el), 0.0, math.radians(az + 90)), 'XYZ')
    C, T = Vector(v['cam']), Vector(v['tgt']); cam.location = C - REF
    if v.get('ortho'): cd.type = 'ORTHO'; cd.ortho_scale = v['ortho']
    else: cd.type = 'PERSP'; cd.angle = math.radians(v.get('lens', 30))
    cam.rotation_euler = (T - C).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(OUT, '%s_%s.png' % (TAG, vn)); bpy.ops.render.render(write_still=True); n += 1
print('R19_VIEW_DONE', n)
