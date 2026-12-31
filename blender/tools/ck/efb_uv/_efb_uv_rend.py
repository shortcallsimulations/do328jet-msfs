# DO328JET texture set 'EFB' review renders: UV checker on the TEX faces of every tex_set 'PED' part (in memory only, nothing saved). args: OUT
import bpy, math, os, sys
from mathutils import Vector
OUT = sys.argv[sys.argv.index('--') + 1]; os.makedirs(OUT, exist_ok=True)
D = bpy.data; sc = bpy.context.scene
TEX = {'M_EFB_Case', 'M_EFB_CaseDark', 'M_EFB_Plate', 'M_EFB_Mount', 'M_EFB_Cup', 'M_EFB_Ball', 'M_EFB_Metal'}
img = D.images.new('_UVCHK', 2048, 2048); img.generated_type = 'COLOR_GRID'
mat = D.materials.new('_M_UVCHK'); mat.use_nodes = True; nt = mat.node_tree
tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = img; uvn = nt.nodes.new('ShaderNodeUVMap'); uvn.uv_map = 'UV_TEX'
nt.links.new(uvn.outputs['UV'], tex.inputs['Vector']); bsdf = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'][0]
nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color']); nt.nodes.active = tex
n = 0
for o in D.objects:
    if o.get('tex_set') == 'EFB' and o.type == 'MESH':
        for i, s in enumerate(o.material_slots):
            if s.material and s.material.name in TEX: s.link = 'OBJECT'; s.material = mat
        n += 1
for o in D.objects:
    if o.type == 'MESH' and (o.name.startswith(('CUT', 'GLASS_', 'LIVE_', 'BAKE_', 'REF_', 'CKPT_Seat', 'CKPT_Yoke', 'CKPT_Column', 'CKPT_YK')) or o.name.endswith(('_Glass', '_Lit')) or '_Lit_' in o.name):
        o.hide_render = True
rd = sc.render; sh = sc.display.shading
rd.engine = 'BLENDER_WORKBENCH'; sh.light = 'STUDIO'; sh.color_type = 'TEXTURE'; sh.show_backface_culling = True; sh.show_cavity = False
rd.resolution_x, rd.resolution_y, rd.resolution_percentage = 1400, 1000, 100; rd.film_transparent = False
rd.image_settings.file_format = 'JPEG'; rd.image_settings.quality = 90
cd = D.cameras.new('_c'); cam = D.objects.new('_c', cd); sc.collection.objects.link(cam); sc.camera = cam; cd.clip_start = 0.005; cd.sensor_fit = 'HORIZONTAL'
CAMS = [('efb_pilot', (0.466, 4.15, 3.163), (0.672, 3.793, 2.892), 35), ('efb_front', (0.40, 3.99, 2.98), (0.672, 3.793, 2.892), 45),
        ('efb_mount', (0.50, 3.88, 3.18), (0.82, 3.70, 2.98), 45), ('efb_back', (0.47, 3.62, 3.22), (0.74, 3.75, 2.94), 50),
        ('efb_r_pilot', (-0.466, 4.15, 3.163), (-0.672, 3.793, 2.892), 35)]
for name, eye, tgt, fov in CAMS:
    eye, tgt = Vector(eye), Vector(tgt)
    cam.location = eye; cam.rotation_mode = 'QUATERNION'; cam.rotation_quaternion = (tgt - eye).to_track_quat('-Z', 'Y'); cd.angle = math.radians(fov)
    rd.filepath = os.path.join(OUT, name + '.jpg'); bpy.ops.render.render(write_still=True)
print('EFBUV_REND_DONE', n)
