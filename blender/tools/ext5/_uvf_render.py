# DO328JET - FUSELAGE UV r3 review renders (background, on the REVIEW COPY only; never saved): the 2D test livery / grid painted on
# the template, shown on the 3D aircraft through the new 'UV_TEX' map. Workbench, texture colour.
#   usage: blender -b <review_uvf4.blend> --python _uvf_render.py -- <out_dir> <livery.png> <grid.png> <check.png>
#   check.png = livery on the side template, MAGENTA everywhere else: magenta on the outer skin = a face outside the template
import bpy, sys, os, json, math
from mathutils import Vector, Matrix
a = sys.argv[sys.argv.index('--')+1:]; OUT, LIV, GRID, CHK = a[0], a[1], a[2], a[3]; os.makedirs(OUT, exist_ok=True)
s = bpy.context.scene; s.frame_set(0)
s.render.engine = 'BLENDER_WORKBENCH'; sh = s.display.shading; sh.light = 'STUDIO'; sh.color_type = 'TEXTURE'
sh.show_shadows = False; sh.show_cavity = False; sh.show_specular_highlight = False; sh.show_backface_culling = True
s.render.image_settings.file_format = 'PNG'; s.view_settings.view_transform = 'Standard'; s.render.resolution_percentage = 100
s.render.film_transparent = False
for o in bpy.data.objects:
    if o.name.startswith(('BAKE_', 'CUT', 'REF_')) or o.get('msfs_env_occluder'): o.hide_render = True
SET = [o for o in bpy.data.objects if o.type == 'MESH' and o.get('tex_set') == 'FUSELAGE']
def mat_for(path, nm):
    m = bpy.data.materials.new(nm); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    im = nt.nodes.new('ShaderNodeTexImage'); im.image = bpy.data.images.load(path); im.interpolation = 'Linear'
    uvn = nt.nodes.new('ShaderNodeUVMap'); uvn.uv_map = 'UV_TEX'
    nt.links.new(uvn.outputs['UV'], im.inputs['Vector']); nt.links.new(im.outputs['Color'], b.inputs['Base Color'])
    nt.nodes.active = im; return m
MAT = {'liv': mat_for(LIV, 'UVF_TEST_LIVERY'), 'grid': mat_for(GRID, 'UVF_TEST_GRID'), 'chk': mat_for(CHK, 'UVF_TEST_CHECK')}
for o in SET:
    me = o.data; L = me.uv_layers.get('UV_TEX')
    if L is None: continue
    me.uv_layers.active = L; L.active_render = True
    if not me.materials: me.materials.append(MAT['liv'])
def set_tex(key):
    for o in SET:
        for i in range(len(o.data.materials)): o.data.materials[i] = MAT[key]
fu = bpy.data.objects['FUS_Fuselage']; W = [fu.matrix_world @ Vector(c) for c in fu.bound_box]
Y0 = min(w.y for w in W); Y1 = max(w.y for w in W); Z0 = min(w.z for w in W); Z1 = max(w.z for w in W); ym = 0.5*(Y0+Y1); zm = 0.5*(Z0+Z1)
L_ = Y1 - Y0
cd = bpy.data.cameras.new('uvfcam'); cam = bpy.data.objects.new('uvfcam', cd); s.collection.objects.link(cam); s.camera = cam
def look(eye, tgt):
    e = Vector(eye); d = (Vector(tgt) - e).normalized(); q = d.to_track_quat('-Z', 'Y')      # horizontal-ish views only
    M = q.to_matrix().to_4x4(); M.translation = e; return M
def basis(eye, X, Y, Z):
    M = Matrix((X, Y, Z)).transposed().to_4x4(); M.translation = Vector(eye); return M
def door(n, off):
    o = bpy.data.objects.get(n)
    if o is None: return None
    B = [o.matrix_world @ Vector(c) for c in o.bound_box]; c = sum(B, Vector()) / 8; return c, c + Vector(off)
V = []
# full sides (ortho): LH from the left (+x), RH from the right (-x)
V.append(('LH_side', 'liv', basis((40, ym, zm), (0, 1, 0), (0, 0, 1), (1, 0, 0)), 'ORTHO', L_*1.03, 2600, 640))
V.append(('RH_side', 'liv', basis((-40, ym, zm), (0, -1, 0), (0, 0, 1), (-1, 0, 0)), 'ORTHO', L_*1.03, 2600, 640))
# top (nose left: camera X = +y, Z = +z), bottom (nose left: X = +y, Z = -z)
V.append(('top', 'liv', basis((0, ym, 40), (0, 1, 0), (-1, 0, 0), (0, 0, 1)), 'ORTHO', L_*1.03, 2600, 800))
V.append(('bottom', 'liv', basis((0, ym, -40), (0, 1, 0), (1, 0, 0), (0, 0, -1)), 'ORTHO', L_*1.03, 2600, 800))
# 3/4 views
V.append(('LH_front34', 'liv', look((9.5, Y0 - 5.0, zm + 2.6), (0, Y0 + 0.42*L_, zm)), 'PERSP', 35, 1800, 1000))
V.append(('RH_rear34', 'liv', look((-9.5, Y1 + 5.0, zm + 2.6), (0, Y0 + 0.55*L_, zm)), 'PERSP', 35, 1800, 1000))
# close-ups across doors: the stripes must run straight over the door edges
for n, off in (('DOOR_Main_L', (3.6, -0.6, 0.3)), ('DOOR_Service_R', (-3.6, 0.6, 0.3)), ('HATCH_TypeIII_L', (3.4, 0.4, 0.4))):
    r = door(n, off)
    if r: V.append(('close_' + n, 'liv', look(r[1], r[0]), 'PERSP', 35, 1400, 1000))
# grid (1 m frames / 0.25 m arc lines on the sides) - shows the template geometry on the aircraft
V.append(('LH_side_grid', 'grid', basis((40, ym, zm), (0, 1, 0), (0, 0, 1), (1, 0, 0)), 'ORTHO', L_*1.03, 2600, 640))
V.append(('LH_front34_grid', 'grid', look((9.5, Y0 - 5.0, zm + 2.6), (0, Y0 + 0.42*L_, zm)), 'PERSP', 35, 1800, 1000))
V.append(('RH_rear34_grid', 'grid', look((-9.5, Y1 + 5.0, zm + 2.6), (0, Y0 + 0.55*L_, zm)), 'PERSP', 35, 1800, 1000))
V.append(('top_chk', 'chk', basis((0, ym, 40), (0, 1, 0), (-1, 0, 0), (0, 0, 1)), 'ORTHO', L_*1.03, 2600, 800))
V.append(('bottom_chk', 'chk', basis((0, ym, -40), (0, 1, 0), (1, 0, 0), (0, 0, -1)), 'ORTHO', L_*1.03, 2600, 800))
V.append(('LH_front34_chk', 'chk', look((9.5, Y0 - 5.0, zm + 2.6), (0, Y0 + 0.42*L_, zm)), 'PERSP', 35, 1800, 1000))
V.append(('RH_low34_chk', 'chk', look((-8.0, Y0 + 0.5*L_ + 3.0, zm - 3.2), (0, Y0 + 0.5*L_, zm - 0.6)), 'PERSP', 35, 1800, 1000))
done = []
for nm, key, M, typ, sz, w, h in V:
    set_tex(key); cam.matrix_world = M; cd.type = typ; cd.clip_start = 0.05; cd.clip_end = 300
    if typ == 'ORTHO': cd.ortho_scale = sz
    else: cd.lens = sz
    s.render.resolution_x = w; s.render.resolution_y = h
    s.render.filepath = os.path.join(OUT, 'uvf3d_%s.png' % nm); bpy.ops.render.render(write_still=True); done.append(nm)
json.dump({'views': done, 'set_objects': len(SET), 'fus': [Y0, Y1, Z0, Z1]}, open(os.path.join(OUT, 'render.json'), 'w'), indent=1)
print('UVF renders done', len(done))
