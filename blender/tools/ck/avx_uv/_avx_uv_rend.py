# DO328JET texture set 'AVX' review renders: UV checker on the TEX faces of every tex_set 'AVX' part (in memory only, nothing saved). args: OUT
import bpy, math, os, sys
from mathutils import Vector
OUT = sys.argv[sys.argv.index('--') + 1]; os.makedirs(OUT, exist_ok=True)
D = bpy.data; sc = bpy.context.scene
TEX = {'M_FGP_Body', 'M_FGP_Bezel', 'M_OH_Back', 'M_FGP_Btn', 'M_OH_Knob', 'M_OH_KnobLine', 'M_FGP_Arrow',
       'M_LC60_Body', 'M_LC60_Face', 'M_LC60_Btn', 'M_CDH_Body', 'M_CDH_Frame', 'M_CDH_Btn'}
img = D.images.new('_UVCHK', 2048, 2048); img.generated_type = 'COLOR_GRID'
mat = D.materials.new('_M_UVCHK'); mat.use_nodes = True; nt = mat.node_tree
tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = img; uvn = nt.nodes.new('ShaderNodeUVMap'); uvn.uv_map = 'UV_TEX'
nt.links.new(uvn.outputs['UV'], tex.inputs['Vector']); bsdf = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'][0]
nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color']); nt.nodes.active = tex
n = 0
for o in D.objects:
    if o.get('tex_set') == 'AVX' and o.type == 'MESH':
        for i, s in enumerate(o.material_slots):
            if s.material and s.material.name in TEX: s.link = 'OBJECT'; s.material = mat
        n += 1
for o in D.objects:
    if o.type == 'MESH' and (o.name.startswith(('CUT', 'GLASS_', 'LIVE_', 'BAKE_', 'REF_', 'CKPT_Seat', 'CKPT_Yoke', 'CKPT_Column', 'CKPT_YK', 'CKPT_EFB')) or o.name.endswith(('_Glass', '_Lit'))):
        o.hide_render = True
rd = sc.render; sh = sc.display.shading
rd.engine = 'BLENDER_WORKBENCH'; sh.light = 'STUDIO'; sh.color_type = 'TEXTURE'; sh.show_backface_culling = True; sh.show_cavity = False
rd.resolution_x, rd.resolution_y, rd.resolution_percentage = 1400, 1000, 100; rd.film_transparent = False
rd.image_settings.file_format = 'JPEG'; rd.image_settings.quality = 90
cd = D.cameras.new('_c'); cam = D.objects.new('_c', cd); sc.collection.objects.link(cam); sc.camera = cam; cd.clip_start = 0.005; cd.sensor_fit = 'HORIZONTAL'
CAMS = [('fgp', (0.0, 3.80, 3.05), (0.0, 3.37, 2.94), 52), ('fgp_L', (0.15, 3.60, 3.00), (0.10, 3.37, 2.94), 34),
        ('chrono', (0.33, 3.55, 2.98), (0.30, 3.35, 2.926), 26), ('cdh', (-0.139, 3.38, 2.81), (-0.139, 3.156, 2.78), 26),
        ('fgp_side', (0.32, 3.55, 3.02), (0.17, 3.37, 2.94), 30)]
for name, eye, tgt, fov in CAMS:
    eye, tgt = Vector(eye), Vector(tgt)
    cam.location = eye; cam.rotation_mode = 'QUATERNION'; cam.rotation_quaternion = (tgt - eye).to_track_quat('-Z', 'Y'); cd.angle = math.radians(fov)
    rd.filepath = os.path.join(OUT, name + '.jpg'); bpy.ops.render.render(write_still=True)
print('AVXUV_REND_DONE', n)
