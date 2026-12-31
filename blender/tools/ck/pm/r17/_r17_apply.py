# r17 photo-match: roof pads -> FLAT style (the author 2026-10-23 on pm_audit/9_roofpad_styles: "Let's go option b").
# Photos 2 / 3 / 5, the in-flight photo and the 'ultra high quality' photo: one smooth flush ceiling panel between the overhead
# console and the visor rail (no cushion, no seam) and a thick dark rounded trim tube along the console side where it meets the ceiling.
# Background build next to the main file (never edits main):
#   blender -b <main.blend> --factory-startup --python _r17_apply.py -- apply_bg <new.blend> <items csv | all> <r17_guard.json>
# Items:
#   A  delete CKPT_CeilPad_L/R (the padded panels, build_ceilpad v1.1): the cockpit lining CKPT_Liner under them is the flush ceiling
#   B  new CKPT_OH_SideTrim_L/R: dark navy round tube (r TR) in the corner between the console side wall (|BL| XW) and the lining,
#      sunk SINK into both, from the console's forward wall end to its aft end, rounded caps; own material M_OHSideTrim
#   C  reading lights L/R re-seated on the lining (as r15 item 6, same plan position / aim, the bulge now lining-coloured M_CkLiner);
#      new lightdef values in the result json (cfg/positions.py + systems.cfg lightdef.18 / 19 at deploy)
import bpy, bmesh, sys, os, json, time, traceback, hashlib, math
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index('--') + 1:]; MODE, OUTP, ITEMS, GUARD = a[0], a[1], a[2], a[3]
D = bpy.data; sc = bpy.context.scene
R = {'mode': MODE, 'items_req': ITEMS, 'items': {}, 'warn': [], 't0': time.strftime('%H:%M:%S')}
SCR = r"C:\dev\do328jet\blender"
TAG = 'pm_r17'; made = []
exec(open(SCR + r"\geo_lib.py", encoding='utf-8').read())
TR, SINK, XW = 0.014, 0.002, 0.300           # trim tube radius, sink into wall / lining, console side |BL|
Y0_MIN = 3.565                               # forward end no further forward than the visor rail's inboard end (photo 3: the tube ends at the header)
NSEG, YSTEP = 28, 0.005
def md5f(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
def md5_mesh(me):
    h = hashlib.md5()
    for v in me.vertices: h.update(('%.6f,%.6f,%.6f;' % tuple(v.co)).encode())
    return h.hexdigest()
G = json.load(open(GUARD))
def guard(n):
    o = D.objects[n]
    if o.data.users > 1: raise RuntimeError(n + ': shared mesh')
    if md5_mesh(o.data) != G[n]: raise RuntimeError(n + ': mesh changed since the guard dump')
    return o
def new_mat(name, src, rgba, rough=None, metal=None):
    if name in D.materials: raise RuntimeError('material exists: ' + name)
    m = D.materials[src].copy() if src else D.materials.new(name)
    m.name = name; m.diffuse_color = rgba
    if rough is not None: m.roughness = rough
    if metal is not None: m.metallic = metal
    return m
dg = None
def rc(o_, d_, dist=1.5, only=None, skip=()):
    global dg
    o_ = Vector(o_); d_ = Vector(d_).normalized()
    for _ in range(12):
        h = sc.ray_cast(dg, o_, d_, distance=dist)
        if not h[0]: return None
        n = h[4].name
        if (n.endswith(('_Click', '_Lit')) or n.startswith(('CUT', 'REF_', 'BP_', 'BAKE_', 'LIVE_')) or h[4].get('tag') == TAG
                or n in skip or (only and n not in only) or h[4].type != 'MESH'):
            o_ = h[1] + d_ * 0.0004; continue
        return h[1].copy(), h[2].normalized(), n
    return None
def wtree(n):
    o = D.objects[n]; oe = o.evaluated_get(dg); me = oe.to_mesh()
    V = [oe.matrix_world @ v.co for v in me.vertices]; F = [tuple(p.vertices) for p in me.polygons]; oe.to_mesh_clear()
    return BVHTree.FromPolygons(V, F)
def frame_z(z, hint=(0, 1, 0)):
    z = Vector(z).normalized(); x = Vector(hint) - z * z.dot(Vector(hint))
    if x.length < 1e-6: x = Vector((1, 0, 0)) - z * z.x
    x.normalize(); y = z.cross(x); return x, y, z
def M4(c, x, y, z):
    return Matrix(((x.x, y.x, z.x, c.x), (x.y, y.y, z.y, c.y), (x.z, y.z, z.z, c.z), (0, 0, 0, 1)))
def ring_pts(c, ex, ey, r, n, rib=0.0, ph=0.0):
    return [c + (ex * math.cos(ph + 2 * math.pi * k / n) + ey * math.sin(ph + 2 * math.pi * k / n)) * (r * (1.0 - rib * (k % 2))) for k in range(n)]
def disc(c, n, r, t, seg=32):
    c = Vector(c); n = Vector(n).normalized(); return cyl(c, c + n * t, r, seg)
def replace_mesh(o, mb, sharp=35, origin=None):
    old = o.data; me = mb.mesh(o.name + '_r17', sharp=sharp, origin=origin)
    o.data = me
    if origin is not None: o.matrix_world = origin
    if old.users == 0: D.meshes.remove(old)
    return me
want = (lambda k: True) if ITEMS == 'all' else (lambda k, S=set(ITEMS.split(',')): k in S)

# ------------------------------------------------------------------------------------------------ A delete the padded panels
def itemA():
    out = {}
    for sd in 'LR':
        o = guard('CKPT_CeilPad_%s' % sd); out[o.name] = len(o.data.polygons); me = o.data
        D.objects.remove(o, do_unlink=True)
        if me.users == 0: D.meshes.remove(me)
    R['items']['A'] = {'deleted_faces': out}

# ------------------------------------------------------------------------------------------------ B console side trim tubes
def itemB():
    guard('OH_Console'); guard('CKPT_Liner')
    TL = wtree('CKPT_Liner'); TC = wtree('OH_Console')
    mt = new_mat('M_OHSideTrim', None, (0.045, 0.058, 0.095, 1.0), rough=0.38, metal=0.0)
    out = {}
    for s, sd in ((1, 'L'), (-1, 'R')):
        def liner(x, y):
            h = TL.ray_cast(Vector((s * x, y, 3.0)), Vector((0, 0, 1)), 1.0)
            if h[0] is None: return None, None
            n = h[1].normalized()
            if n.z > 0: n = -n
            return h[0], n
        def wall(y):
            p, _ = liner(XW + 0.003, y)
            if p is None: return False
            h = TC.ray_cast(Vector((s * (XW + 0.03), y, p.z - 0.006)), Vector((-s, 0, 0)), 0.06)
            return h[0] is not None and abs(abs(h[0].x) - XW) < 0.004
        ys = [3.40 + 0.002 * k for k in range(0, 451)]
        ok = [y for y in ys if wall(y)]
        if not ok: raise RuntimeError('trim %s: no console wall' % sd)
        y0, y1 = max(min(ok) + 0.004, Y0_MIN), max(ok) - 0.004
        n = max(8, int(round((y1 - y0) / YSTEP)))
        xc = XW + TR - SINK; C = []
        for i in range(n + 1):
            y = y0 + (y1 - y0) * i / n
            p, nn = liner(xc, y)
            if p is None: raise RuntimeError('trim %s: no lining at y %.3f' % (sd, y))
            C.append(Vector((s * xc, y, p.z - (TR - SINK) / abs(nn.z))))
        Z = [c.z for c in C]                                     # light smoothing (lining facets)
        for _ in range(3):
            Z = [Z[0]] + [(Z[i - 1] + 2 * Z[i] + Z[i + 1]) / 4 for i in range(1, len(Z) - 1)] + [Z[-1]]
        for c, z in zip(C, Z): c.z = z
        rings = []
        def ring_at(c, t, r):
            e1 = Vector((s, 0, 0)); e1 = (e1 - t * e1.dot(t)).normalized(); e2 = t.cross(e1)
            return [c + (e1 * math.cos(2 * math.pi * k / NSEG) + e2 * math.sin(2 * math.pi * k / NSEG)) * r for k in range(NSEG)]
        T = []
        for i in range(len(C)):
            t = (C[min(i + 1, len(C) - 1)] - C[max(i - 1, 0)]).normalized(); T.append(t)
        NC = 5
        for j in range(NC, 0, -1):                                # forward cap (quarter circle)
            ph = (math.pi / 2) * j / (NC + 0.35)
            rings.append(ring_at(C[0] - T[0] * TR * math.sin(ph), T[0], TR * math.cos(ph)))
        for c, t in zip(C, T): rings.append(ring_at(c, t, TR))
        for j in range(1, NC + 1):                                # aft cap
            ph = (math.pi / 2) * j / (NC + 0.35)
            rings.append(ring_at(C[-1] + T[-1] * TR * math.sin(ph), T[-1], TR * math.cos(ph)))
        mb = MB().add(loop_tube(rings, cap0=True, cap1=True), mt, smooth=True)
        o = mb.build('CKPT_OH_SideTrim_%s' % sd, [D.collections['INT_Cockpit']], sharp=0)
        o['detail'] = ('Overhead console side trim %s (r17, flat ceiling style): dark round tube r %.0f mm in the corner between the console side '
                       'wall and the ceiling lining, STA %.3f-%.3f (photos 3 / UHQ) - static' % (sd, TR * 1000, y0, y1))
        # clearance: tube vs panel faces (everything of the console's faces inboard of the wall)
        out[sd] = {'y0': round(y0, 4), 'y1': round(y1, 4), 'rings': len(rings), 'z_fwd': round(C[0].z, 4), 'z_aft': round(C[-1].z, 4)}
    R['items']['B'] = out

# ------------------------------------------------------------------------------------------------ C reading lights on the lining
def itemC():
    out = {}
    blk = D.materials['M_PM_SpotBlack']; lin = D.materials['M_CkLiner']
    for s, sd in ((1, 'L'), (-1, 'R')):
        objs = {k: guard('CKPT_ReadLt_%s%s' % (sd, k)) for k in ('', '_Knob', '_Lit', '_Click')}
        old_lit = sum((objs['_Lit'].matrix_world @ v.co for v in objs['_Lit'].data.vertices), Vector()) / len(objs['_Lit'].data.vertices)
        h = rc(Vector((s * 0.60, 4.00, 3.20)), (0, 0, 1), only={'CKPT_Liner'})
        if not h: raise RuntimeError('reading light %s: no lining' % sd)
        hp, hn, _ = h
        if hn.z > 0: hn = -hn
        ex, ey, ez = frame_z(hn, (0, 1, 0))
        tgt = Vector((s * 0.44, 3.98, 2.58))
        aa, bb, hh = 0.042, 0.034, 0.024; NR, NS = 9, 40; rings = []
        for i in range(NR):
            th = (math.pi / 2) * i / (NR - 1) * 0.985
            rings.append([hp + ex * (aa * math.cos(th) * math.cos(2 * math.pi * k / NS)) + ey * (bb * math.cos(th) * math.sin(2 * math.pi * k / NS)) + ez * (hh * math.sin(th) - 0.003) for k in range(NS)])
        Vb, Fb = loop_tube(rings, cap0=False, cap1=True)
        pc = hp + ez * 0.010
        ax = (tgt - pc).normalized()
        bx_, by_, bz_ = frame_z(ax, (0, 1, 0))
        L0, L1, RB = 0.0, 0.040, 0.0145
        mbk = MB()
        r0 = ring_pts(pc + ax * L0, bx_, by_, RB, 48, rib=0.07); r1 = ring_pts(pc + ax * (L1 - 0.004), bx_, by_, RB, 48, rib=0.07)
        r2 = ring_pts(pc + ax * (L1 - 0.003), bx_, by_, RB * 1.02, 48); r3 = ring_pts(pc + ax * L1, bx_, by_, RB * 1.02, 48)
        r4 = ring_pts(pc + ax * L1, bx_, by_, RB * 0.80, 48); r5 = ring_pts(pc + ax * (L1 - 0.0025), bx_, by_, RB * 0.80, 48)
        mbk.add(loop_tube([r0, r1, r2, r3, r4, r5], cap0=True, cap1=False), blk, smooth=False)
        mbk.add(box(pc + ax * (L1 - 0.010) + bx_ * (RB * 1.005), bx_, by_, ax, 0.0004, 0.0010, 0.006), D.materials['M_OH_KnobLine'])
        Mk = M4(pc, bx_, by_, ax)
        replace_mesh(objs['_Knob'], mbk, sharp=40, origin=Mk)
        mbh = MB(); mbh.add((Vb, Fb), lin, smooth=True)
        lc = pc + ax * (L1 - 0.0025)
        mbh.add(disc(lc - ax * 0.0006, ax, RB * 0.80, 0.0004, seg=40), D.materials['M_GS_FloodLens'])
        replace_mesh(objs[''], mbh, sharp=40)
        objs['']['detail'] = ('reading light %s (TMJ Lights Fig. 5 %s): soft lining-coloured bulge with a ribbed black spot on the flush ceiling, near the '
                              'outboard edge aft of the A-post top (r15 item 6, re-seated on the lining r17)' % (sd, '2LR' if s > 0 else '3LR'))
        ml = MB().add(disc(lc - ax * 0.0002 + ax * 0.0001, ax, RB * 0.78, 0.0003, seg=40), D.materials['M_OH_LitW'])
        replace_mesh(objs['_Lit'], ml, sharp=0)
        mc = MB().add(cyl(pc - ax * 0.004, pc + ax * (L1 + 0.004), 0.022, 24), D.materials['M_OH_Click'])
        replace_mesh(objs['_Click'], mc, sharp=0)
        for o in objs.values(): o['pm_r17'] = 'r17_itemC'
        lp = lc + ax * 0.004
        d = tgt - lp; hd = math.degrees(math.atan2(d.x, -d.y)); pt = math.degrees(math.atan2(d.z, math.hypot(d.x, d.y)))
        out[sd] = {'hit': [round(c, 4) for c in hp], 'n': [round(c, 3) for c in hn], 'axis': [round(c, 3) for c in ax],
                   'moved_mm': round((lc - old_lit).length * 1000, 1),
                   'light_p_sta_bl_wl': [round(lp.y, 3), round(lp.x, 3), round(lp.z, 3)],
                   'rot': '%.0f,0,%.0f' % (pt, hd), 'local_pos': '%.3f, %.3f, %.3f' % ((9.887 - lp.y) / 0.3048, -lp.x / 0.3048, (lp.z - 2.5) / 0.3048)}
    R['items']['C'] = out

try:
    sc.frame_set(0); R['base_md5'] = md5f(D.filepath)
    if R['base_md5'] != G.get('_main_md5'): raise RuntimeError('base file is not the guard main ' + R['base_md5'])
    dg = bpy.context.evaluated_depsgraph_get()
    for k, f in (('A', itemA), ('B', itemB), ('C', itemC)):
        if want(k):
            f(); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    R['made'] = made; R['ok'] = True
    if MODE == 'apply_bg':
        if os.path.normcase(os.path.dirname(OUTP)) != os.path.normcase(os.path.dirname(D.filepath)): raise RuntimeError('new file must sit next to the main file')
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=OUTP); R['new_md5'] = md5f(OUTP)
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-3000:]
R['t1'] = time.strftime('%H:%M:%S')
json.dump(R, open(OUTP + '.json', 'w'), indent=1); print('R17_DONE', R.get('ok'), R.get('err', '')[-300:])
