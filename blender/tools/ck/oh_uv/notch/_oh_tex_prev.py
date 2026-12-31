# Texture set 'OH' preview renders (EEVEE, background, nothing saved) on the UV review copy (review/oh_uv/DO328JET_review_oh_uv.blend):
# DO328_OH_ALBD / DO328_OH_COMP on the set's TEX faces (UV_TEX), AO applied as the sim gets it (COMP R is already 0.5 + 0.5 AO; multiplied
# into the base colour here - EEVEE has no AO input); every other material its viewport colour (= what msfs_export writes); LTX lettering
# with its atlas (BLEND).  Same light / hide lists as _ltx_rend2.py.
# blender -b <review.blend> --factory-startup --python _oh_tex_prev.py -- <TEXDIR> <OUT> <TAG> <views.json>[,<views2.json>]
import bpy, sys, os, math, json
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; TEXD, OUT, TAG, VJ = a[0], a[1], a[2], a[3]; os.makedirs(OUT, exist_ok=True)
D = bpy.data; sc = bpy.context.scene; sc.frame_set(0)
TEX = set(json.load(open(r"C:\dev\do328jet\blender\tools\ck\oh_uv\_oh_uv_ctl.json"))['tex'])
for c in D.collections:
    if c.name.startswith('EXT'): c.hide_render = True
for o in D.objects:
    if o.name.startswith(('CUT', 'BAKE_', 'REF_', 'BP_')) or o.name.endswith('_Lit') or '_Lit_' in o.name or 'Click' in o.name or o.name.startswith('INT_EnvOccluder'): o.hide_render = True
    if o.type == 'LIGHT': o.hide_render = True
for m in D.materials:
    if not m.use_nodes or not m.node_tree: continue
    for p in m.node_tree.nodes:
        if p.type == 'BSDF_PRINCIPLED' and not p.inputs['Base Color'].is_linked: p.inputs['Base Color'].default_value = tuple(m.diffuse_color)
alb = D.images.load(os.path.join(TEXD, 'DO328_OH_ALBD.PNG')); alb.colorspace_settings.name = 'sRGB'
cmp_ = D.images.load(os.path.join(TEXD, 'DO328_OH_COMP.PNG')); cmp_.colorspace_settings.name = 'Non-Color'
for mn in TEX:
    m = D.materials.get(mn)
    if m is None: continue
    m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); P = nt.nodes.new('ShaderNodeBsdfPrincipled'); nt.links.new(P.outputs[0], out.inputs[0])
    uv = nt.nodes.new('ShaderNodeUVMap'); uv.uv_map = 'UV_TEX'
    bc = nt.nodes.new('ShaderNodeTexImage'); bc.image = alb; nt.links.new(uv.outputs['UV'], bc.inputs['Vector'])
    cm = nt.nodes.new('ShaderNodeTexImage'); cm.image = cmp_; nt.links.new(uv.outputs['UV'], cm.inputs['Vector'])
    sp = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(cm.outputs['Color'], sp.inputs['Color'])
    mul = nt.nodes.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs['Factor'].default_value = 1.0
    cr = nt.nodes.new('ShaderNodeCombineColor'); nt.links.new(sp.outputs['Red'], cr.inputs[0]); nt.links.new(sp.outputs['Red'], cr.inputs[1]); nt.links.new(sp.outputs['Red'], cr.inputs[2])
    nt.links.new(bc.outputs['Color'], mul.inputs[6]); nt.links.new(cr.outputs['Color'], mul.inputs[7])
    nt.links.new(mul.outputs[2], P.inputs['Base Color']); nt.links.new(sp.outputs['Green'], P.inputs['Roughness']); nt.links.new(sp.outputs['Blue'], P.inputs['Metallic'])
eng = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items]
sc.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in eng else 'BLENDER_EEVEE_NEXT'
sc.world = sc.world or D.worlds.new('W'); sc.world.use_nodes = True
bg = sc.world.node_tree.nodes.get('Background')
if bg: bg.inputs['Color'].default_value = (0.5, 0.52, 0.55, 1.0); bg.inputs['Strength'].default_value = 0.35
sc.view_settings.view_transform = 'Standard'
ld = D.lights.new('TXL', 'AREA'); ld.energy = 4.0; ld.size = 0.6; L = D.objects.new('TXL', ld); sc.collection.objects.link(L)
cd = D.cameras.new('TXC'); cam = D.objects.new('TXC', cd); sc.collection.objects.link(cam); sc.camera = cam; cd.clip_start = 0.01
V = {}
for p in VJ.split(','): V.update(json.load(open(p)))
for vn, v in V.items():
    lt = v.get('light', [[0.0, 3.95, 3.30], [0.0, 3.36, 2.94]]); L.location = lt[0]; ld.energy = float(v.get('light_w', 4.0))
    if bg: bg.inputs['Strength'].default_value = float(v.get('world', 0.35))
    L.rotation_euler = (Vector(lt[1]) - Vector(lt[0])).to_track_quat('-Z', 'Y').to_euler()
    C, T, fov = v['look']; cam.location = C; cam.rotation_euler = (Vector(T) - Vector(C)).to_track_quat('-Z', 'Y').to_euler(); cd.angle = math.radians(fov)
    sc.render.resolution_x, sc.render.resolution_y = v.get('W', 1600), v.get('H', 900)
    sc.eevee.taa_render_samples = int(v.get('samples', 64))
    sc.render.filepath = os.path.join(OUT, '%s_%s.png' % (TAG, vn)); bpy.ops.render.render(write_still=True)
print('OH_TEX_PREV_DONE', OUT)
