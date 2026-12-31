# DU textures review (background, a COPY of the main file - nothing saved): _du_tex_assign on the copy, Eevee renders with the real
# M_DU_Bezel_TX node tree (albedo + COMP), every other material its viewport colour, glass hidden.  args after '--': OUTDIR TAG
import bpy, math, os, sys
from mathutils import Vector
argv = sys.argv[sys.argv.index('--') + 1:]; OUT, TAG = argv[0], argv[1]; os.makedirs(OUT, exist_ok=True)
D = bpy.data
G = {'__name__': 'du_tex_assign'}; exec(open(r"C:\dev\do328jet\blender\tools\ck\du_uv\_du_tex_assign.py", encoding='utf-8').read(), G)
R = G['assign'](); print('ASSIGN', R)
for mm in D.materials:
    if mm.name == 'M_DU_Bezel_TX' or not mm.node_tree: continue
    pb = next((n for n in mm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if pb is None: continue
    pb.inputs['Base Color'].default_value = tuple(mm.diffuse_color); pb.inputs['Roughness'].default_value = mm.roughness
    pb.inputs['Metallic'].default_value = mm.metallic
for o in D.objects:
    if o.type == 'MESH' and ('Glass' in o.name or o.name.startswith('GLASS_') or 'Glass' in ''.join(s.material.name for s in o.material_slots if s.material)):
        o.hide_render = True
sc = bpy.context.scene
sc.render.engine = 'BLENDER_EEVEE'; sc.render.resolution_x, sc.render.resolution_y = 1600, 1000
w = D.worlds.new('_prev'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.55, 0.57, 0.6, 1); w.node_tree.nodes['Background'].inputs['Strength'].default_value = 1.2
sc.world = w
for o in list(D.objects):
    if o.type == 'LIGHT': o.hide_render = True
ld = D.lights.new('_sun', 'SUN'); ld.energy = 2.5; lo = D.objects.new('_sun', ld); sc.collection.objects.link(lo); lo.rotation_euler = (math.radians(35), 0, math.radians(160))
for n in ('CAB_FCD_Door', 'CAB_PartitionFwd', 'CAB_PartitionFwdTrim', 'CAB_BulkheadEntranceL'):
    if D.objects.get(n): D.objects[n].hide_render = True
cd = D.cameras.new('_cam'); co = D.objects.new('_cam', cd); sc.collection.objects.link(co); sc.camera = co
def shot(name, eye, tgt, lens):
    eye, tgt = Vector(eye), Vector(tgt); co.location = eye; co.rotation_euler = (tgt - eye).to_track_quat('-Z', 'Y').to_euler(); cd.lens = lens; cd.clip_start = 0.01
    sc.render.filepath = os.path.join(OUT, '%s_%s.png' % (name, TAG)); bpy.ops.render.render(write_still=True)
mfd = D.objects['CKPT_DU_MFD_L_Bezel'].matrix_world.translation; pfd = D.objects['CKPT_DU_PFD_L_Bezel'].matrix_world.translation
eye = Vector((0.466, 4.150, 3.163))
shot('dutx_pilot', eye, (mfd + pfd) / 2 + Vector((0.12, 0, 0)), 24)
shot('dutx_panel', Vector((0.0, 4.10, 3.05)), Vector((0.0, 3.25, 2.70)), 30)
shot('dutx_mfd_front', mfd + Vector((0.0, 0.55, 0.12)), mfd, 50)
shot('dutx_sensor', mfd + Vector((-0.02, 0.22, -0.05)), mfd + Vector((-0.07, 0, -0.085)), 70)
print('DU_TX_REVIEW_DONE', R)
