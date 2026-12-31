# Door-area pass: before / after review renders (read-only, background, nothing saved).
#   blender -b <blend> --python dr_views.py -- <out_dir> <CAB_CARGO_ALBD.png> <CAB_DECALS_ALBD.png>
# Workbench.  CAB_CARGO texture on the set faces (o['tex_slots'] of BAG_* and, after the build, DOOR_BaggageLiner_L) via a temporary
# material per object (nothing shared is touched); cabin decals textured (M_CabDecal); rails grey (as the pano renders); lit sign
# symbols drawn bright (the lit nodes are shown).
import bpy, sys, json, math, os, numpy as np
from mathutils import Euler, Vector
a = sys.argv[sys.argv.index('--') + 1:]; OUT, CARGO, DEC = a[0], a[1], a[2]; os.makedirs(OUT, exist_ok=True)
D = bpy.data; sc = bpy.context.scene; sc.frame_set(0)
V = json.load(open(r"C:\dev\do328jet\blender\tools\ck\cab\views_cabpano.json"))
sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading; sh.light = 'STUDIO'; sh.show_cavity = True; sh.cavity_type = 'BOTH'; sh.show_shadows = False
sh.color_type = 'TEXTURE'; sc.display.render_aa = '8'; sc.render.resolution_percentage = 100
def img_mat(name, path, base=None):
    m = D.materials.new(name); m.use_nodes = True; nt = m.node_tree; n = nt.nodes.new('ShaderNodeTexImage'); n.image = D.images.load(path); nt.nodes.active = n
    if base is not None: m.diffuse_color = base.diffuse_color
    return m
cargo_img = D.images.load(CARGO) if os.path.exists(CARGO) else None
R = {'cargo_tex': bool(cargo_img), 'textured': {}}
for o in D.objects:
    ts = o.get('tex_slots')
    if o.type != 'MESH' or not ts or not (o.name.startswith('BAG_') or o.name == 'DOOR_BaggageLiner_L') or cargo_img is None: continue
    if o.data.uv_layers.get('UV_TEX'): o.data.uv_layers.active = o.data.uv_layers['UV_TEX']
    k = 0
    for s_ in o.material_slots:
        if s_.material and s_.material.name in list(ts):
            m = D.materials.new('TMP_CARGO_%s_%d' % (o.name, k)); m.use_nodes = True; n = m.node_tree.nodes.new('ShaderNodeTexImage'); n.image = cargo_img
            m.node_tree.nodes.active = n; s_.link = 'OBJECT'; s_.material = m; k += 1
    R['textured'][o.name] = k
for o in D.objects:                                       # second set (UV_TEX2): the baggage door's inner skin (door-area pass r1d)
    ts2 = o.get('tex_slots2')
    if o.type != 'MESH' or not ts2 or o.name != 'DOOR_Baggage_L' or cargo_img is None or not o.data.uv_layers.get('UV_TEX2'): continue
    o.data.uv_layers.active = o.data.uv_layers['UV_TEX2']; o.data.uv_layers['UV_TEX2'].active_render = True
    k = 0
    for s_ in o.material_slots:
        if s_.material and s_.material.name in list(ts2):
            m = D.materials.new('TMP_CARGO2_%d' % k); m.use_nodes = True; n = m.node_tree.nodes.new('ShaderNodeTexImage'); n.image = cargo_img
            m.node_tree.nodes.active = n; s_.link = 'OBJECT'; s_.material = m; k += 1
    R['textured'][o.name + ' (UV_TEX2)'] = k
if os.path.exists(DEC):
    dimg = D.images.load(DEC); m = D.materials.get('M_CabDecal')
    if m and m.use_nodes:
        n = m.node_tree.nodes.new('ShaderNodeTexImage'); n.image = dimg; m.node_tree.nodes.active = n
tmp = D.materials.new('TMP_RailSim'); tmp.diffuse_color = (0.58, 0.58, 0.57, 1.0)
for n in ('DOOR_MainRailsStowed_L', 'DOOR_MainRails_L'):
    for s_ in D.objects[n].material_slots:
        if s_.material and s_.material.name in ('M_Chrome', 'M_Alu'): s_.material = tmp
for mn, col in (('M_OH_LitA', (1.0, 0.55, 0.08, 1.0)), ('M_OH_LitR', (1.0, 0.12, 0.08, 1.0))):
    m = D.materials.get(mn)
    if m: m.diffuse_color = col
for o in D.objects:
    if o.name.startswith(('COLLISION_', 'REF_', 'INT_EnvOccluder')): o.hide_render = True
fcd = []
for o in D.objects:
    p = o
    while p is not None and p.name != 'CAB_FCD_Door': p = p.parent
    if p is not None and not o.hide_render: fcd.append(o)
cd = D.cameras.new('DV'); cam = D.objects.new('DV', cd); sc.collection.objects.link(cam); sc.camera = cam; cd.clip_start = 0.01; cd.clip_end = 80
def shoot(name, w, h):
    sc.render.resolution_x, sc.render.resolution_y = w, h; sc.render.filepath = os.path.join(OUT, name + '.png'); bpy.ops.render.render(write_still=True)
def look(eye, tgt, lens, up_roll=0.0):
    cam.rotation_mode = 'XYZ'; cam.location = Vector(eye); cam.rotation_euler = (Vector(tgt) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
    cd.sensor_fit = 'HORIZONTAL'; cd.sensor_width = 36; cd.lens = lens
def wc(o, mats=None):
    M = o.matrix_world; dg = bpy.context.evaluated_depsgraph_get(); ev = o.evaluated_get(dg); me = ev.to_mesh(); P = []; N = np.zeros(3)
    for p in me.polygons:
        s_ = o.material_slots[p.material_index].material if p.material_index < len(o.material_slots) else None
        if mats is None or (s_ is not None and s_.name in mats) or (s_ is not None and s_.name.startswith('TMP_CARGO_')):
            P += [(M @ me.vertices[v].co)[:] for v in p.vertices]; N += np.array((M.to_3x3() @ p.normal)[:]) * p.area
    ev.to_mesh_clear(); P = np.array(P)
    return P.mean(0), N / max(np.linalg.norm(N), 1e-9), P
# 1. entrance pano 'left' face (door shut, cockpit door hidden): flip-step panel + forward rail
for o in fcd: o.hide_render = True
v = V['ent21_left']; cam.location = Vector(v[0]); cam.rotation_mode = 'XYZ'; cam.rotation_euler = Euler(v[4], 'XYZ'); cd.sensor_fit = 'HORIZONTAL'
cd.angle = math.radians(90.0); shoot('pano_left', 1792, 1792)
v = V['ent21_front']; cam.location = Vector(v[0]); cam.rotation_euler = Euler(v[4], 'XYZ'); cd.angle = math.radians(90.0); shoot('pano_front', 1792, 1792)
for o in fcd: o.hide_render = False
# 2. rail + flip step close-ups from the aisle
look((0.02, 5.95, 2.62), (0.62, 5.25, 2.55), 24); shoot('rail_aisle', 1400, 1400)
look((0.05, 5.48, 2.98), (0.60, 5.48, 3.02), 26); shoot('flip_panel', 1400, 1200)
# 3. FSB symbols: FA sign box top row, one LH PSU, one RH PSU
c, n, P = wc(D.objects['CAB_FA_INFO_FSB'])                # sign plane STA 5.109, read from aft (+y)
look(c + np.array([0.0, 0.30, -0.03]), c + np.array([0.04, 0.0, -0.025]), 60); shoot('fsb_fa', 1400, 900)
look(c + np.array([0.0, 0.12, -0.01]), c, 60); shoot('fsb_fa_zoom', 1400, 900)
for on, tag in (('CAB_PSU_LitFSB_L', 'fsb_psu_l'), ('CAB_PSU_LitFSB_R', 'fsb_psu_r')):
    o = D.objects[on]; M = o.matrix_world; vs = np.array([(M @ v.co)[:] for v in o.data.vertices]); y0 = vs[:, 1].min()
    sel = vs[vs[:, 1] < y0 + 0.05]; c = sel.mean(0); nz = np.array([-0.35 if c[0] > 0 else 0.35, 0.25, -1.0]); nz /= np.linalg.norm(nz)
    look(c + nz * 0.32, c, 60); shoot(tag, 1400, 900)
# 4. baggage door liner: from inside the hold (door shut) and from outside (door open, frame 100)
def inb(c):                                               # towards the fuselage centre line at the door (the liner faces that way)
    v = np.array([-c[0], 0.0, 2.55 - c[2]]); return v / np.linalg.norm(v)
c, n, P = wc(D.objects['DOOR_BaggageLiner_L'], {'M_BagDoorLiner', 'M_BagDoorLinerTex'})
look(c + inb(c) * 1.05 + np.array([0.0, 0.30, 0.0]), c, 20); shoot('bag_in', 1400, 1400)
sc.frame_set(100)                                   # door open (parallel to the skin, aft of the opening): the liner faces the fuselage, so the
c, n, P = wc(D.objects['DOOR_BaggageLiner_L'], {'M_BagDoorLiner', 'M_BagDoorLinerTex'})   # skin / cabin are hidden for this one view
n = inb(c)
hid = [o for o in D.objects if o.name.startswith(('FUS_', 'BAG_', 'CAB_', 'INT_', 'WING_', 'PYL_', 'NAC_', 'ENG_')) and not o.hide_render]
for o in hid: o.hide_render = True
look(c + n * 1.7 + np.array([0.0, 0.35, 0.10]), c, 24); shoot('bag_open', 1400, 1400)
for o in hid: o.hide_render = False
look(c + np.array([1.2, 2.6, 0.25]), c + np.array([0.0, -0.6, 0.0]), 24); shoot('bag_open_outside', 1600, 1200)
sc.frame_set(0)
json.dump(R, open(os.path.join(OUT, 'views.json'), 'w'), indent=1, default=float)
print('DR_VIEWS_DONE')
