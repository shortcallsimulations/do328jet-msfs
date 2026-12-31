# texture-set preview render (background, nothing saved): Painter export on the set's textured faces (UV_TEX), Eevee.
# args after '--': TEXDIR OUTDIR TAG SET PREFIX  (from tools/ck/du_uv/_du_tex_prev.py)
# args after '--': TEXDIR OUTDIR TAG
import bpy, math, os, sys
from mathutils import Vector
argv = sys.argv[sys.argv.index('--') + 1:]
TEX, OUT, TAG, SET, PFX = argv[0], argv[1], argv[2], argv[3], argv[4]
os.makedirs(OUT, exist_ok=True)
D = bpy.data
TEXMATS = {'AVX': {'M_FGP_Body', 'M_FGP_Bezel', 'M_OH_Back', 'M_FGP_Btn', 'M_OH_Knob', 'M_OH_KnobLine', 'M_FGP_Arrow', 'M_LC60_Body', 'M_LC60_Face',
                   'M_LC60_Btn', 'M_CDH_Body', 'M_CDH_Frame', 'M_CDH_Btn'},
           'STBY': {'M_IN_Case', 'M_STBY_BezelA', 'M_STBY_BezelB', 'M_STBY_Ring', 'M_STBY_Mask', 'M_GP_Screw', 'M_STBY_Plane', 'M_STBY_PlaneK',
                    'M_STBY_Flag', 'M_STBY_Knob', 'M_OH_KnobLine', 'M_CMP_Body', 'M_CMP_Interior', 'M_OH_Back', 'M_OH_Chrome', 'M_CMP_Plate',
                    'M_CMP_Bayonet', 'M_CMP_CardBlk'}}[SET]
m = D.materials.new('M_%s_TexPreview' % SET); m.use_nodes = True; nt = m.node_tree; P = nt.nodes['Principled BSDF']
def img(fn, cs):
    i = D.images.load(os.path.join(TEX, fn)); i.colorspace_settings.name = cs; return i
def tex(fn, cs):
    n = nt.nodes.new('ShaderNodeTexImage'); n.image = img(fn, cs)
    uv = nt.nodes.new('ShaderNodeUVMap'); uv.uv_map = 'UV_TEX'; nt.links.new(uv.outputs['UV'], n.inputs['Vector']); return n
nt.links.new(tex(PFX + '_BaseColor.1001.png', 'sRGB').outputs['Color'], P.inputs['Base Color'])
nt.links.new(tex(PFX + '_Roughness.1001.png', 'Non-Color').outputs['Color'], P.inputs['Roughness'])
nt.links.new(tex(PFX + '_Metallic.1001.png', 'Non-Color').outputs['Color'], P.inputs['Metallic'])
# context: every other material shows its viewport colour (the model's materials carry their colour in diffuse_color - the exporter's source)
for mm in D.materials:
    if mm is m or not mm.node_tree: continue
    pb = next((n for n in mm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if pb is None: continue
    pb.inputs['Base Color'].default_value = tuple(mm.diffuse_color); pb.inputs['Roughness'].default_value = mm.roughness
    pb.inputs['Metallic'].default_value = mm.metallic
for o in D.objects:
    if o.type != 'MESH': continue
    if o.get('tex_set') == SET:                       # set parts: drop only their glass faces (in memory), keep the part visible
        import bmesh
        gl = {i for i, s_ in enumerate(o.material_slots) if s_.material and 'Glass' in s_.material.name}
        if gl:
            if o.data.users > 1: o.data = o.data.copy()
            bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index in gl], context='FACES_ONLY'); bm.to_mesh(o.data); bm.free()
        continue
    if 'Glass' in o.name or o.name.startswith('GLASS_') or 'Glass' in ''.join(s_.material.name for s_ in o.material_slots if s_.material):
        o.hide_render = True
n_done = 0
for o in D.objects:
    if o.type == 'MESH' and o.get('tex_set') == SET and 'UV_TEX' in o.data.uv_layers:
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
for o in D.objects:
    if o.type == 'MESH' and (o.name.startswith(('CUT', 'REF_', 'LIVE_', 'BAKE_')) or o.name.endswith('_Click')): o.hide_render = True
sc.view_settings.exposure = float(os.environ.get('PREV_EXPOSURE', '0.8'))
for n in ('CAB_FCD_Door', 'CAB_PartitionFwd', 'CAB_PartitionFwdTrim', 'CAB_BulkheadEntranceL'):
    if D.objects.get(n): D.objects[n].hide_render = True
cd = D.cameras.new('_cam'); co = D.objects.new('_cam', cd); sc.collection.objects.link(co); sc.camera = co
def shot(name, eye, tgt, lens):
    eye, tgt = Vector(eye), Vector(tgt); co.location = eye; d = tgt - eye; co.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); cd.lens = lens; cd.clip_start = 0.01
    sc.render.filepath = os.path.join(OUT, '%s_%s.png' % (name, TAG)); bpy.ops.render.render(write_still=True)
eye = Vector((0.466, 4.150, 3.163))
if SET == 'AVX':
    fgp = D.objects['GS_FGP'].matrix_world.translation; ch = D.objects['GS_Chrono_L'].matrix_world.translation; cdh = D.objects['CKPT_CDH'].matrix_world.translation
    shot('avx_pilot', eye, fgp + Vector((0.12, 0, -0.02)), 30)
    shot('avx_fgp', fgp + Vector((0.0, 0.42, 0.10)), fgp, 45)
    shot('avx_fgp_close', fgp + Vector((0.10, 0.22, 0.06)), fgp + Vector((0.07, 0, 0)), 50)
    shot('avx_chrono', ch + Vector((0.03, 0.20, 0.05)), ch, 60)
    shot('avx_cdh', cdh + Vector((0.04, 0.24, 0.05)), cdh, 55)
else:
    adi = D.objects['CKPT_StbyADI'].matrix_world.translation; cmp_ = D.objects['CKPT_StbyCompass'].matrix_world.translation
    shot('stby_pilot', eye, adi + Vector((0, 0, -0.045)), 22)
    shot('stby_front', adi + Vector((0.0, 0.40, -0.02)), adi + Vector((0, 0, -0.045)), 45)
    shot('stby_adi', adi + Vector((0.03, 0.20, 0.02)), adi, 55)
    shot('stby_compass', cmp_ + Vector((0.05, 0.26, -0.08)), cmp_, 45)
    shot('stby_compass_pilot', cmp_ + Vector((0.20, 0.42, -0.06)), cmp_, 40)
print('TEX_PREV_DONE', SET, n_done)
