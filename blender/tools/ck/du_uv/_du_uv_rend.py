# DO328JET texture set 'DU' review renders: UV checker on every tex_set 'DU' part (in memory only, nothing saved). args: OUT
import bpy, math, os, sys
from mathutils import Vector
OUT = sys.argv[sys.argv.index('--') + 1]; os.makedirs(OUT, exist_ok=True)
D = bpy.data; sc = bpy.context.scene
img = D.images.new('_UVCHK', 2048, 2048); img.generated_type = 'COLOR_GRID'
mat = D.materials.new('_M_UVCHK'); mat.use_nodes = True; nt = mat.node_tree
tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = img; uvn = nt.nodes.new('ShaderNodeUVMap'); uvn.uv_map = 'UV_TEX'
nt.links.new(uvn.outputs['UV'], tex.inputs['Vector']); bsdf = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'][0]
nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color']); nt.nodes.active = tex
n = 0
for o in D.objects:
    if o.get('tex_set') == 'DU' and o.type == 'MESH':
        for i in range(len(o.material_slots)): o.material_slots[i].link = 'OBJECT'; o.material_slots[i].material = mat
        n += 1
for o in D.objects:
    if o.type == 'MESH' and (o.name.startswith(('CUT', 'GLASS_', 'LIVE_', 'BAKE_', 'REF_')) or o.name.endswith('_Glass') or o.name in ('CAB_FCD_Door', 'CAB_PartitionFwd', 'CAB_PartitionFwdTrim', 'CAB_BulkheadEntranceL')):
        o.hide_render = True
rd = sc.render; sh = sc.display.shading
rd.engine = 'BLENDER_WORKBENCH'; sh.light = 'STUDIO'; sh.color_type = 'TEXTURE'; sh.show_backface_culling = True; sh.show_cavity = False
rd.resolution_x, rd.resolution_y, rd.resolution_percentage = 1400, 1000, 100; rd.film_transparent = False
cd = D.cameras.new('_c'); cam = D.objects.new('_c', cd); sc.collection.objects.link(cam); sc.camera = cam; cd.clip_start = 0.005; cd.sensor_fit = 'HORIZONTAL'
CAMS = [('panel', (0.436, 4.15, 3.163), (0.0, 3.17, 2.69), 58), ('pfd_close', (0.40, 3.62, 2.86), (0.464, 3.167, 2.703), 30),
        ('mfd_close', (0.12, 3.55, 2.84), (0.2725, 3.167, 2.703), 30), ('keys', (0.33, 3.42, 2.72), (0.2725, 3.175, 2.60), 18),
        ('eicas_side', (-0.10, 3.40, 2.78), (0.0, 3.167, 2.69), 34)]
for name, eye, tgt, fov in CAMS:
    eye, tgt = Vector(eye), Vector(tgt)
    cam.location = eye; cam.rotation_mode = 'QUATERNION'; cam.rotation_quaternion = (tgt - eye).to_track_quat('-Z', 'Y'); cd.angle = math.radians(fov)
    rd.filepath = os.path.join(OUT, name + '.png'); bpy.ops.render.render(write_still=True)
print('DUUV_REND_DONE', n)
