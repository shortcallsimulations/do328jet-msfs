# FA jump-seat area r4 review renders (read-only, background; nothing saved).   blender -b <blend> --python fa_r4_views.py -- <out_dir>
# Workbench, textured decals (CAB_DECALS atlas on M_CabDecal so the pictograms / panel lettering show), rails grey (as pano_faces_render).
#   pano_front / pano_left : the solved D-CIRJ entrance cube cameras (views_cabpano.json ent21_*), cockpit door hidden (open in the pano),
#                            OCCUPIED legend hidden (unlit in the pano)
#   wide                   : same eye, 120 deg rectilinear (like the author's wide screenshot)
#   aisle / header / seat34 / curtain : close-ups
import bpy, sys, json, math, os, glob
from mathutils import Euler, Vector
ARGS = sys.argv[sys.argv.index('--') + 1:]; OUT = ARGS[0]; ATL = ARGS[1] if len(ARGS) > 1 else None; os.makedirs(OUT, exist_ok=True)   # r4d: optional atlas override
D = bpy.data; sc = bpy.context.scene; sc.frame_set(0)
V = json.load(open(r"C:\dev\do328jet\blender\tools\ck\cab\views_cabpano.json"))
sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading; sh.light = 'STUDIO'; sh.show_cavity = True; sh.cavity_type = 'BOTH'; sh.show_shadows = False
sc.display.render_aa = '8'; sc.render.resolution_percentage = 100
atlas = ATL if (ATL and os.path.exists(ATL)) else None
for pat in ([] if atlas else (r"C:\dev\do328jet\blender\tex\DO328_CAB_DECALS_ALBD.PNG", r"C:\dev\do328jet\**\DO328_CAB_DECALS_ALBD.PNG",
            r"<Documents>\MyFSProjects\DO328-Jet\PackageSources\**\DO328_CAB_DECALS_ALBD.PNG")):
    hits = glob.glob(pat, recursive=True)
    if hits: atlas = hits[0]; break
if atlas:
    img = D.images.load(atlas)
    for mn in ('M_CabDecal',):
        m = D.materials.get(mn)
        if m and m.use_nodes:
            n = m.node_tree.nodes.new('ShaderNodeTexImage'); n.image = img; m.node_tree.nodes.active = n
    sh.color_type = 'TEXTURE'
else:
    sh.color_type = 'MATERIAL'
print('ATLAS', atlas)
tmp = D.materials.new('TMP_RailSim'); tmp.diffuse_color = (0.58, 0.58, 0.57, 1.0)
for n in ('DOOR_MainRailsStowed_L', 'DOOR_MainRails_L'):
    for s_ in D.objects[n].material_slots:
        if s_.material and s_.material.name in ('M_Chrome', 'M_Alu'): s_.material = tmp
for o in D.objects:
    if o.name.startswith(('COLLISION_', 'REF_', 'INT_EnvOccluder')): o.hide_render = True
fcd = []
for o in D.objects:
    p = o
    while p is not None and p.name != 'CAB_FCD_Door': p = p.parent
    if p is not None and not o.hide_render: fcd.append(o)
occ = D.objects.get('CAB_FA_INFO_OCC')
cd = D.cameras.new('FV'); cam = D.objects.new('FV', cd); sc.collection.objects.link(cam); sc.camera = cam; cd.clip_start = 0.02; cd.clip_end = 60
def shoot(name, w, h):
    sc.render.resolution_x, sc.render.resolution_y = w, h; sc.render.filepath = os.path.join(OUT, name + '.png'); bpy.ops.render.render(write_still=True)
def look(eye, tgt, lens):
    cam.rotation_mode = 'XYZ'; cam.location = Vector(eye); cam.rotation_euler = (Vector(tgt) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
    cd.sensor_fit = 'HORIZONTAL'; cd.sensor_width = 36; cd.lens = lens
# pano-matched (door shut = frame 0, cockpit door hidden, OCCUPIED unlit)
for o in fcd: o.hide_render = True
if occ: occ.hide_render = True
for fn in ('front', 'left'):
    v = V['ent21_' + fn]; cam.location = Vector(v[0]); cam.rotation_mode = 'XYZ'; cam.rotation_euler = Euler(v[4], 'XYZ')
    cd.sensor_fit = 'HORIZONTAL'; cd.angle = math.radians(90.0); shoot('pano_' + fn, 1792, 1792)
v = V['ent21_front']; cam.location = Vector(v[0]); cam.rotation_euler = Euler(v[4], 'XYZ'); cd.angle = math.radians(120.0); shoot('wide', 2580, 1080)
for o in fcd: o.hide_render = False
look((-0.05, 6.45, 3.25), (0.40, 5.05, 2.70), 22); shoot('aisle', 1600, 1100)
look((-0.28, 5.55, 2.80), (0.36, 5.10, 2.70), 20); shoot('seat34', 1400, 1400)
look((0.32, 5.42, 2.90), (0.63, 5.03, 2.78), 28); shoot('curtain', 1400, 1400)
if occ: occ.hide_render = False
look((0.30, 5.62, 3.05), (0.33, 5.107, 3.18), 45); shoot('header', 1600, 1100)
print('FA_R4_VIEWS_DONE')
