# DO328JET texture set 'STBY' review renders: UV checker on the TEX faces of every tex_set 'STBY' part (in memory only, nothing saved).
# Glass faces of the instruments are deleted in memory so the checker inside the bezels is visible.  args: OUT
import bpy, bmesh, math, os, sys
from mathutils import Vector
OUT = sys.argv[sys.argv.index('--') + 1]; os.makedirs(OUT, exist_ok=True)
D = bpy.data; sc = bpy.context.scene
TEX = {'M_IN_Case', 'M_STBY_BezelA', 'M_STBY_BezelB', 'M_STBY_Ring', 'M_STBY_Mask', 'M_GP_Screw', 'M_STBY_Plane', 'M_STBY_PlaneK',
       'M_STBY_Flag', 'M_STBY_Knob', 'M_OH_KnobLine', 'M_CMP_Body', 'M_CMP_Interior', 'M_OH_Back', 'M_OH_Chrome', 'M_CMP_Plate',
       'M_CMP_Bayonet', 'M_CMP_CardBlk'}
img = D.images.new('_UVCHK', 2048, 2048); img.generated_type = 'COLOR_GRID'
mat = D.materials.new('_M_UVCHK'); mat.use_nodes = True; nt = mat.node_tree
tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = img; uvn = nt.nodes.new('ShaderNodeUVMap'); uvn.uv_map = 'UV_TEX'
nt.links.new(uvn.outputs['UV'], tex.inputs['Vector']); bsdf = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'][0]
nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color']); nt.nodes.active = tex
n = 0
for o in D.objects:
    if o.get('tex_set') == 'STBY' and o.type == 'MESH':
        me = o.data; gl = {i for i, m in enumerate(me.materials) if m and 'Glass' in m.name}
        if gl:
            bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index in gl], context='FACES_ONLY')
            bm.to_mesh(me); bm.free(); me.update()
        for i, s in enumerate(o.material_slots):
            if s.material and s.material.name in TEX: s.link = 'OBJECT'; s.material = mat
        n += 1
for o in D.objects:
    if o.type == 'MESH' and (o.name.startswith(('CUT', 'GLASS_', 'LIVE_', 'BAKE_', 'REF_', 'CKPT_Seat', 'CKPT_Yoke', 'CKPT_Column', 'CKPT_YK', 'CKPT_EFB')) or o.name.endswith(('_Glass', '_Lit', '_Click'))):
        o.hide_render = True
rd = sc.render; sh = sc.display.shading
rd.engine = 'BLENDER_WORKBENCH'; sh.light = 'STUDIO'; sh.color_type = 'TEXTURE'; sh.show_backface_culling = True; sh.show_cavity = False
rd.resolution_x, rd.resolution_y, rd.resolution_percentage = 1400, 1000, 100; rd.film_transparent = False
rd.image_settings.file_format = 'JPEG'; rd.image_settings.quality = 90
cd = D.cameras.new('_c'); cam = D.objects.new('_c', cd); sc.collection.objects.link(cam); sc.camera = cam; cd.clip_start = 0.005; cd.sensor_fit = 'HORIZONTAL'
ADI = (0.139, 3.145, 2.776); ALT = (0.139, 3.158, 2.687); CMP = (0.0, 3.291, 3.205); MID = (0.139, 3.152, 2.732)
CAMS = [('stby', (0.139, 3.55, 2.80), MID, 30), ('stby_pilot', (0.466, 4.15, 3.163), MID, 12),
        ('stby_side', (0.33, 3.42, 2.80), MID, 30), ('adi', (0.10, 3.33, 2.80), ADI, 30), ('alt', (0.17, 3.34, 2.70), ALT, 30),
        ('compass', (0.05, 3.55, 3.12), CMP, 22), ('compass_pilot', (0.466, 4.15, 3.163), CMP, 9), ('compass_side', (0.20, 3.36, 3.17), CMP, 30)]
for name, eye, tgt, fov in CAMS:
    eye, tgt = Vector(eye), Vector(tgt)
    cam.location = eye; cam.rotation_mode = 'QUATERNION'; cam.rotation_quaternion = (tgt - eye).to_track_quat('-Z', 'Y'); cd.angle = math.radians(fov)
    rd.filepath = os.path.join(OUT, name + '.jpg'); bpy.ops.render.render(write_still=True)
print('STBYUV_REND_DONE', n)
