# DO328JET texture set 'PED' review renders: UV checker on the TEX faces of every tex_set 'PED' part (in memory only, nothing saved). args: OUT
import bpy, math, os, sys
from mathutils import Vector
OUT = sys.argv[sys.argv.index('--') + 1]; os.makedirs(OUT, exist_ok=True)
D = bpy.data; sc = bpy.context.scene
TEX = {'M_PedKnob', 'M_PedKey', 'M_PedUnit', 'M_PedUnitFace', 'M_PedSlot', 'M_PedDzus', 'M_PedGrey', 'M_PedKeyBar', 'M_PedKnobLine', 'M_PedRecess'}
img = D.images.new('_UVCHK', 4096, 4096); img.generated_type = 'COLOR_GRID'
mat = D.materials.new('_M_UVCHK'); mat.use_nodes = True; nt = mat.node_tree
tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = img; uvn = nt.nodes.new('ShaderNodeUVMap'); uvn.uv_map = 'UV_TEX'
nt.links.new(uvn.outputs['UV'], tex.inputs['Vector']); bsdf = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'][0]
nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color']); nt.nodes.active = tex
n = 0
for o in D.objects:
    if o.get('tex_set') == 'PED' and o.type == 'MESH':
        for i, s in enumerate(o.material_slots):
            if s.material and s.material.name in TEX: s.link = 'OBJECT'; s.material = mat
        n += 1
for o in D.objects:
    if o.type == 'MESH' and (o.name.startswith(('CUT', 'GLASS_', 'LIVE_', 'BAKE_', 'REF_', 'CKPT_Seat', 'CKPT_Yoke', 'CKPT_Column', 'CKPT_YK', 'CKPT_EFB')) or o.name.endswith(('_Glass', '_Lit')) or '_Lit_' in o.name):
        o.hide_render = True
rd = sc.render; sh = sc.display.shading
rd.engine = 'BLENDER_WORKBENCH'; sh.light = 'STUDIO'; sh.color_type = 'TEXTURE'; sh.show_backface_culling = True; sh.show_cavity = False
rd.resolution_x, rd.resolution_y, rd.resolution_percentage = 1400, 1000, 100; rd.film_transparent = False
rd.image_settings.file_format = 'JPEG'; rd.image_settings.quality = 90
cd = D.cameras.new('_c'); cam = D.objects.new('_c', cd); sc.collection.objects.link(cam); sc.camera = cam; cd.clip_start = 0.005; cd.sensor_fit = 'HORIZONTAL'
CAMS = [('ped_all', (0.0, 3.62, 2.98), (0.0, 3.30, 2.50), 50), ('cdu', (0.0, 3.51758, 2.83004), (0.0, 3.2839, 2.5054), 40),
        ('rmu_l', (0.1302, 3.481892, 2.683216), (0.1302, 3.33, 2.4722), 38), ('audio_l', (0.146, 3.391592, 2.748316), (0.146, 3.2397, 2.5373), 40),
        ('select', (0.0, 3.512224, 2.612052), (0.0, 3.3837, 2.4335), 40), ('side', (0.30, 3.50, 2.75), (0.05, 3.30, 2.50), 40)]
for name, eye, tgt, fov in CAMS:
    eye, tgt = Vector(eye), Vector(tgt)
    cam.location = eye; cam.rotation_mode = 'QUATERNION'; cam.rotation_quaternion = (tgt - eye).to_track_quat('-Z', 'Y'); cd.angle = math.radians(fov)
    rd.filepath = os.path.join(OUT, name + '.jpg'); bpy.ops.render.render(write_still=True)
print('PEDUV_REND_DONE', n)
