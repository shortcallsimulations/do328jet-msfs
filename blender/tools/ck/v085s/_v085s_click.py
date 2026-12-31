# DO328JET v0.85s click-area review (background, REVIEW COPY).  args after '--': OUT TAG ANG_L ANG_R [save]
#  'save': reshape CKPT_PED_PWR_<s>_Click to the knob core (24 x 24 mm section round the knob axis, full knob length up to the G/A cap) and save.
#  Renders from the cameras.cfg pilot eye (BL 0.466): plain / old mouse area / new mouse area, levers at ANG_L / ANG_R.
#  Mouse area drawn as MSFS appears to pick it: the part's bounding box squared to the aircraft axes (matches the 18:41 CLR report).
import bpy, bmesh, math, os, sys, json
from mathutils import Vector, Matrix
argv = sys.argv[sys.argv.index('--') + 1:]
OUT, TAG, AL, AR = argv[0], argv[1], float(argv[2]), float(argv[3]); SAVE = len(argv) > 4 and argv[4] == 'save'
os.makedirs(OUT, exist_ok=True)
D = bpy.data
def ob(n): return D.objects.get(n)
LEV = {s: ob('CKPT_PED_PWR_' + s) for s in 'LR'}
HALF = 0.012
if SAVE:
    for s in 'LR':
        c = ob('CKPT_PED_PWR_%s_Click' % s); me = c.data
        xs = [v.co.x for v in me.vertices]; x0, x1 = min(xs), max(xs)
        L = LEV[s]; K = [L.data.materials.find(n) for n in ('M_PedPwrKnob', 'M_PedKnobRing')]
        pts = [L.data.vertices[i].co for p in L.data.polygons if p.material_index in K for i in p.vertices]
        yc = (min(p.y for p in pts) + max(p.y for p in pts)) / 2; zc = (min(p.z for p in pts) + max(p.z for p in pts)) / 2
        bm = bmesh.new(); vv = [bm.verts.new((x, y, z)) for x in (x0, x1) for y in (yc - HALF, yc + HALF) for z in (zc - HALF, zc + HALF)]
        bmesh.ops.convex_hull(bm, input=vv); bm.to_mesh(me); bm.free(); me.update()
        c['detail'] = ('v0.85s r2 (the author 2026-10-19: "click spot on throttle seems a bit too big can\'t hit some buttons on the CDU because of it"): '
                       'invisible mouse box = the core of the %s power-lever knob (24 x 24 mm round the knob axis, knob length up to the G/A cap); '
                       'MSFS picks a node by its bounding box, so the box stays inside the knob silhouette from the pilot eye at every lever angle; '
                       'blade / hub no longer clickable; make_cfg quad_components clicks on this node' % s)
        c['v085s_core'] = [round(v, 4) for v in (x0, x1, yc - HALF, yc + HALF, zc - HALF, zc + HALF)]
    bpy.ops.wm.save_mainfile()
    print('V085S_RECLICK_SAVED', [ob('CKPT_PED_PWR_%s_Click' % s)['v085s_core'] for s in 'LR'])
# lever-local bounding boxes: old = lever node + children (minus the click box), new = click box
def lbox(s, old):
    L = LEV[s]; inv = L.matrix_world.inverted(); pts = []
    objs = [L] + [c for c in L.children_recursive if c.type == 'MESH' and not c.name.endswith('_Click')] if old else [ob('CKPT_PED_PWR_%s_Click' % s)]
    for o in objs:
        for v in o.bound_box: pts.append(inv @ (o.matrix_world @ Vector(v)))
    return [min(p[i] for p in pts) for i in range(3)], [max(p[i] for p in pts) for i in range(3)]
BOX = {k: {s: lbox(s, k == 'old') for s in 'LR'} for k in ('old', 'new')}
for s, a in (('L', AL), ('R', AR)): LEV[s].rotation_euler.x = math.radians(a)
bpy.context.view_layer.update()
def mk(name, s, kind, col):
    lo, hi = BOX[kind][s]; M = LEV[s].matrix_world
    cs = [M @ Vector((x, y, z)) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
    a = [min(c[i] for c in cs) for i in range(3)]; b = [max(c[i] for c in cs) for i in range(3)]
    me = D.meshes.new(name); bm = bmesh.new(); vv = [bm.verts.new((x, y, z)) for x in (a[0], b[0]) for y in (a[1], b[1]) for z in (a[2], b[2])]
    bmesh.ops.convex_hull(bm, input=vv); bm.to_mesh(me); bm.free()
    m = D.materials.get('M_v085s_' + kind) or D.materials.new('M_v085s_' + kind); m.diffuse_color = col; me.materials.append(m)
    o = D.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o, a, b
for o in D.objects:
    if o.name.startswith('CKPT_PED_PWR_') and o.name.endswith('_Click'): o.hide_render = True; o.hide_viewport = True
eye = Vector((0.466, 4.150, 3.163))
def look(name, tgt, fov, W=1400, H=1000):
    tgt = Vector(tgt); f = (tgt - eye).normalized(); up = Vector((0, 0, 1)); x = f.cross(up).normalized(); y = f.cross(x).normalized()
    return {'name': name, 'R': [list(x), list(y), list(f)], 'C': list(eye), 'f': (W / 2) / math.tan(math.radians(fov) / 2), 'W': W, 'H': H,
            'cx': 0.0, 'cy': 0.0, 'clip': 0.01, 'clip_end': 20}
CAM = look('x', (0.035, 3.40, 2.46), 24)
info = {}
for kind, col in (('plain', None), ('old', (0.95, 0.15, 0.10, 1.0)), ('new', (1.0, 0.0, 1.0, 1.0))):
    made = []
    if col:
        for s in 'LR':
            o, a, b = mk('_v085s_%s_%s' % (kind, s), s, kind, col); made.append(o); info['%s_%s' % (kind, s)] = [a, b]
    bpy.context.view_layer.update()
    c = dict(CAM); c['name'] = 'click_%s_%s' % (TAG, kind)
    g = {'__name__': '__main__', 'CAMS': [c], 'OUT': OUT, 'MODES': ['mat'], 'HIDE': ['CAB_FCD_Door', 'CAB_PartitionFwd', 'CAB_PartitionFwdTrim', 'CAB_BulkheadEntranceL']}
    exec(open(r"C:\dev\do328jet\blender\tools\ck\cr\rend_photocam_far.py", encoding='utf-8').read(), g)
    for o in made: D.objects.remove(o, do_unlink=True)
# projected key labels for the sheet: pixel positions of CDU / select keys
W, H = 1400, 1000; Rm = CAM['R']; fx = CAM['f']
def proj(p):
    d = p - eye; X = Vector(Rm[0]).dot(d); Y = Vector(Rm[1]).dot(d); Z = Vector(Rm[2]).dot(d)
    return [round(W / 2 + fx * X / Z, 1), round(H / 2 + fx * Y / Z, 1)]
lab = {}
for n in ('CDU_CLR', 'CDU_DEL', 'CDU_KX', 'CDU_KY', 'CDU_KZ', 'CDU_SLASH', 'CDU_DASH', 'SELECT_MFD1', 'SELECT_SG', 'SELECT_MFD2', 'SELECT_ATTHDG', 'SELECT_DAU', 'SELECT_ADC', 'GUST'):
    o = ob('CKPT_PED_' + n)
    if o: lab[n] = proj(o.matrix_world @ (sum((Vector(v) for v in o.bound_box), Vector()) / 8))
json.dump({'lab': lab, 'boxes': info, 'ang': [AL, AR]}, open(os.path.join(OUT, 'click_%s.json' % TAG), 'w'), indent=1)
print('V085S_CLICK_DONE', TAG)
