# LTX review renders (EEVEE): the glareshield panels from the captain's eye, close-ups, and small "far" frames (few pixels per letter,
# the sim's problem case).  blender -b <file.blend> --python _ltx_rend.py -- <out_dir> <tag> <views.json>
import bpy, sys, os, math, json
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; OUT, TAG, VJ = a[0], a[1], a[2]; os.makedirs(OUT, exist_ok=True)
D = bpy.data; sc = bpy.context.scene; sc.frame_set(0)
for c in D.collections:
    if c.name.startswith('EXT'): c.hide_render = True
for o in D.objects:
    if o.name.startswith(('CUT', 'BAKE_', 'REF_', 'BP_')) or ((o.name.endswith('_Lit') or '_Lit_' in o.name) and not os.environ.get('LTX_SHOW_LIT')) or 'Click' in o.name or o.name.startswith('INT_EnvOccluder'): o.hide_render = True
    if o.type == 'LIGHT': o.hide_render = True
# untextured materials: the viewport colour is what msfs_export writes (the node trees are mostly a default 0.8 grey) - in memory only
for m in D.materials:
    if not m.use_nodes or not m.node_tree: continue
    for p in m.node_tree.nodes:
        if p.type == 'BSDF_PRINCIPLED' and not p.inputs['Base Color'].is_linked: p.inputs['Base Color'].default_value = tuple(m.diffuse_color)
eng = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items]
sc.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in eng else 'BLENDER_EEVEE_NEXT'
sc.world = sc.world or D.worlds.new('W'); sc.world.use_nodes = True
bg = sc.world.node_tree.nodes.get('Background')
if bg: bg.inputs['Color'].default_value = (0.5, 0.52, 0.55, 1.0); bg.inputs['Strength'].default_value = 0.35
sc.view_settings.view_transform = 'Standard'
ld = D.lights.new('LTXL', 'AREA'); ld.energy = float(os.environ.get('LTX_LIGHT_W', '4.0')); ld.size = 0.6; L = D.objects.new('LTXL', ld); sc.collection.objects.link(L)
L.location = (0.0, 3.95, 3.30); L.rotation_euler = (Vector((0.0, 3.36, 2.94)) - L.location).to_track_quat('-Z', 'Y').to_euler()
cd = D.cameras.new('LTXC'); cam = D.objects.new('LTXC', cd); sc.collection.objects.link(cam); sc.camera = cam; cd.clip_start = 0.01
V = json.load(open(VJ))
for vn, v in V.items():
    lt = v.get('light', [[0.0, 3.95, 3.30], [0.0, 3.36, 2.94]]); L.location = lt[0]; ld.energy = float(v.get('light_w', os.environ.get('LTX_LIGHT_W', '4.0')))
    if bg: bg.inputs['Strength'].default_value = float(v.get('world', 0.35))
    L.rotation_euler = (Vector(lt[1]) - Vector(lt[0])).to_track_quat('-Z', 'Y').to_euler()
    C, T, fov = v['look']; cam.location = C; cam.rotation_euler = (Vector(T) - Vector(C)).to_track_quat('-Z', 'Y').to_euler(); cd.angle = math.radians(fov)
    sc.render.resolution_x, sc.render.resolution_y = v.get('W', 1600), v.get('H', 900)
    sc.eevee.taa_render_samples = int(v.get('samples', 64))      # samples 1 = no anti-aliasing, like geometry in the sim from afar
    sc.render.filepath = os.path.join(OUT, '%s_%s.png' % (TAG, vn)); bpy.ops.render.render(write_still=True)
print('LTX_REND_DONE', OUT)
