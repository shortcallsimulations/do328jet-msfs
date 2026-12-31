# DU texture preview render (background, review copy r2 - nothing saved): Painter export on the DU bezel faces (UV_TEX), Eevee.
# args after '--': TEXDIR OUTDIR TAG
import bpy, math, os, sys
from mathutils import Vector
argv = sys.argv[sys.argv.index('--') + 1:]
TEX, OUT, TAG = argv[0], argv[1], argv[2]
os.makedirs(OUT, exist_ok=True)
D = bpy.data
TEXMATS = {'M_DU_Face', 'M_DU_Strip', 'M_DU_Mask', 'M_DU_Cell', 'M_DU_Key', 'M_GP_Screw'}
m = D.materials.new('M_DU_TexPreview'); m.use_nodes = True; nt = m.node_tree; P = nt.nodes['Principled BSDF']
def img(fn, cs):
    i = D.images.load(os.path.join(TEX, fn)); i.colorspace_settings.name = cs; return i
def tex(fn, cs):
    n = nt.nodes.new('ShaderNodeTexImage'); n.image = img(fn, cs)
    uv = nt.nodes.new('ShaderNodeUVMap'); uv.uv_map = 'UV_TEX'; nt.links.new(uv.outputs['UV'], n.inputs['Vector']); return n
nt.links.new(tex('DU_bezels_DU_BaseColor.png', 'sRGB').outputs['Color'], P.inputs['Base Color'])
nt.links.new(tex('DU_bezels_DU_Roughness.png', 'Non-Color').outputs['Color'], P.inputs['Roughness'])
nt.links.new(tex('DU_bezels_DU_Metallic.png', 'Non-Color').outputs['Color'], P.inputs['Metallic'])
# context: every other material shows its viewport colour (the model's materials carry their colour in diffuse_color - the exporter's source)
for mm in D.materials:
    if mm is m or not mm.node_tree: continue
    pb = next((n for n in mm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if pb is None: continue
    pb.inputs['Base Color'].default_value = tuple(mm.diffuse_color); pb.inputs['Roughness'].default_value = mm.roughness
    pb.inputs['Metallic'].default_value = mm.metallic
for o in D.objects:
    if o.type == 'MESH' and ('Glass' in o.name or o.name.startswith('GLASS_') or 'Glass' in ''.join(s_.material.name for s_ in o.material_slots if s_.material)):
        o.hide_render = True
n_done = 0
for o in D.objects:
    if o.type == 'MESH' and o.get('tex_set') == 'DU' and 'UV_TEX' in o.data.uv_layers:
        me = o.data; names = [s.material.name if s.material else '' for s in o.material_slots]
        me.materials.append(m); k = len(me.materials) - 1
        for p in me.polygons:
            if names[p.material_index] in TEXMATS: p.material_index = k
        n_done += 1
sc = bpy.context.scene
sc.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items] else 'BLENDER_EEVEE_NEXT'
sc.render.resolution_x, sc.render.resolution_y = 1600, 1000; sc.render.film_transparent = False
w = D.worlds.new('_prev'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.55, 0.57, 0.6, 1); w.node_tree.nodes['Background'].inputs['Strength'].default_value = 1.2
sc.world = w
for o in list(D.objects):
    if o.type == 'LIGHT': o.hide_render = True
ld = D.lights.new('_sun', 'SUN'); ld.energy = 2.5; lo = D.objects.new('_sun', ld); sc.collection.objects.link(lo); lo.rotation_euler = (math.radians(35), 0, math.radians(160))
for n in ('CAB_FCD_Door', 'CAB_PartitionFwd', 'CAB_PartitionFwdTrim', 'CAB_BulkheadEntranceL'):
    if D.objects.get(n): D.objects[n].hide_render = True
cd = D.cameras.new('_cam'); co = D.objects.new('_cam', cd); sc.collection.objects.link(co); sc.camera = co
def shot(name, eye, tgt, lens):
    eye, tgt = Vector(eye), Vector(tgt); co.location = eye; d = tgt - eye; co.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); cd.lens = lens; cd.clip_start = 0.01
    sc.render.filepath = os.path.join(OUT, '%s_%s.png' % (name, TAG)); bpy.ops.render.render(write_still=True)
mfd = D.objects['CKPT_DU_MFD_L_Bezel'].matrix_world.translation; pfd = D.objects['CKPT_DU_PFD_L_Bezel'].matrix_world.translation
eye = Vector((0.466, 4.150, 3.163))
shot('du_pilot', eye, (mfd + pfd) / 2, 32)
shot('du_mfd_front', mfd + Vector((0.0, 0.55, 0.12)), mfd, 50)
shot('du_mfd_close', mfd + Vector((0.08, 0.30, 0.02)), mfd + Vector((0, 0, -0.07)), 50)
shot('du_sensor', mfd + Vector((-0.02, 0.22, -0.05)), mfd + Vector((-0.07, 0, -0.085)), 70)
print('DU_PREV_DONE', n_done)
