# texture set 'EFB' preview renders (background, nothing saved): Painter glTF export (EFB_baseColor_1001 / EFB_occlusionRoughnessMetallic_1001)
# on the set's TEX faces (UV_TEX); AO applied as the sim will get it (0.5 + 0.5 AO, multiplied into the base colour here - EEVEE has no AO
# input); every other material its viewport colour (= what msfs_export writes); same cameras / light as the lettering review (_ltx_rend.py).
# blender -b <review.blend> --python _efb_tex_prev.py -- <TEXDIR> <OUT> <TAG> <views.json>
import bpy, sys, os, math, json
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; TEXD, OUT, TAG, VJ = a[0], a[1], a[2], a[3]; os.makedirs(OUT, exist_ok=True)
D = bpy.data; sc = bpy.context.scene; sc.frame_set(0)
TEX = {'M_EFB_Case', 'M_EFB_CaseDark', 'M_EFB_Plate', 'M_EFB_Mount', 'M_EFB_Cup', 'M_EFB_Ball', 'M_EFB_Metal'}
for m in D.materials:
    if not m.use_nodes or not m.node_tree: continue
    for p in m.node_tree.nodes:
        if p.type == 'BSDF_PRINCIPLED' and not p.inputs['Base Color'].is_linked: p.inputs['Base Color'].default_value = tuple(m.diffuse_color)
m = D.materials.new('M_EFB_TexPreview'); m.use_nodes = True; nt = m.node_tree; P = nt.nodes['Principled BSDF']
uv = nt.nodes.new('ShaderNodeUVMap'); uv.uv_map = 'UV_TEX'
def tex(fn, cs):
    n = nt.nodes.new('ShaderNodeTexImage'); i = D.images.load(os.path.join(TEXD, fn)); i.colorspace_settings.name = cs; n.image = i
    nt.links.new(uv.outputs['UV'], n.inputs['Vector']); return n
bc = tex('EFB_baseColor_1001.png', 'sRGB'); orm = tex('EFB_occlusionRoughnessMetallic_1001.png', 'Non-Color')
sep = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(orm.outputs['Color'], sep.inputs['Color'])
ao = nt.nodes.new('ShaderNodeMath'); ao.operation = 'MULTIPLY_ADD'; ao.inputs[1].default_value = 0.5; ao.inputs[2].default_value = 0.5
nt.links.new(sep.outputs['Red'], ao.inputs[0])
mul = nt.nodes.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs['Factor'].default_value = 1.0
nt.links.new(bc.outputs['Color'], mul.inputs[6]); nt.links.new(ao.outputs[0], mul.inputs[7])
nt.links.new(mul.outputs[2], P.inputs['Base Color']); nt.links.new(sep.outputs['Green'], P.inputs['Roughness']); nt.links.new(sep.outputs['Blue'], P.inputs['Metallic'])
n_done = 0
NOTEX = bool(os.environ.get('PREV_NOTEX'))          # 'now' renders: same scene / cameras, no texture
for o in D.objects:
    if not NOTEX and o.type == 'MESH' and o.get('tex_set') == 'EFB' and 'UV_TEX' in o.data.uv_layers:
        me = o.data
        if me.users > 1: o.data = me = me.copy()
        names = [s.material.name if s.material else '' for s in o.material_slots]
        me.materials.append(m); k = len(me.materials) - 1
        for p in me.polygons:
            if names[p.material_index] in TEX: p.material_index = k
        n_done += 1
for c in D.collections:
    if c.name.startswith('EXT'): c.hide_render = True
for o in D.objects:
    if o.name.startswith(('CUT', 'BAKE_', 'REF_', 'BP_')) or o.name.endswith(('_Lit', '_Click')) or '_Lit_' in o.name: o.hide_render = True
    if o.type == 'LIGHT': o.hide_render = True
    if o.type == 'MESH' and (o.name.startswith(('GLASS_', 'CKPT_Yoke', 'CKPT_YK', 'CKPT_Column', 'INT_EnvOccluder')) or o.name.endswith('_Glass') or 'Click' in o.name): o.hide_render = True
eng = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items]
sc.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in eng else 'BLENDER_EEVEE_NEXT'
sc.world = sc.world or D.worlds.new('W'); sc.world.use_nodes = True
bg = sc.world.node_tree.nodes.get('Background')
if bg: bg.inputs['Color'].default_value = (0.5, 0.52, 0.55, 1.0)
sc.view_settings.view_transform = 'Standard'
ld = D.lights.new('LTXL', 'AREA'); ld.size = 0.6; L = D.objects.new('LTXL', ld); sc.collection.objects.link(L)
cd = D.cameras.new('LTXC'); cam = D.objects.new('LTXC', cd); sc.collection.objects.link(cam); sc.camera = cam; cd.clip_start = 0.01
V = json.load(open(VJ))
for vn, v in V.items():
    lt = v.get('light', [[0.0, 3.95, 3.30], [0.0, 3.36, 2.94]]); L.location = lt[0]; ld.energy = float(v.get('light_w', 2.5))
    if bg: bg.inputs['Strength'].default_value = float(v.get('world', 0.3))
    L.rotation_euler = (Vector(lt[1]) - Vector(lt[0])).to_track_quat('-Z', 'Y').to_euler()
    C, T, fov = v['look']; cam.location = C; cam.rotation_euler = (Vector(T) - Vector(C)).to_track_quat('-Z', 'Y').to_euler(); cd.angle = math.radians(fov)
    sc.render.resolution_x, sc.render.resolution_y = v.get('W', 1600), v.get('H', 1000)
    sc.eevee.taa_render_samples = int(v.get('samples', 64))
    sc.render.filepath = os.path.join(OUT, '%s_%s.png' % (TAG, vn)); bpy.ops.render.render(write_still=True)
print('EFB_TEX_PREV_DONE', n_done)
