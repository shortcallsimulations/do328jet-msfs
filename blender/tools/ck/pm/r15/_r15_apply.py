# r15 photo-match items 5-14 (2026-10-23, the author overnight: "go through the whole list and I'll approve it in the morning").
# Background build next to the main file (never edits main):
#   blender -b <main.blend> --factory-startup --python _r15_apply.py -- apply_bg <new.blend> <items csv | all> <r15_guard.json>
# Items (audit doc claude/photo_match_audit_v100.md):
#   5  sun visor L/R: blue see-through panel on a ribbed pivot knob, arm to a carriage on the visor rail (static, deployed at the
#      forward top of the side window as in the in-flight photo)
#   6  reading lights L/R: black ribbed spot under a soft headliner bulge near the outboard ceiling edge, just aft of the A-post top
#      (names / props / clip rdl_<s> kept; the ribbed spot is the ON/OFF DIM knob, RZ about its own axis); new lightdef values in
#      the result json (cfg/positions.py at deploy)
#   7  A-post: two compass-correction cards + small round button on the LH post, round fitting on the RH post (texture
#      DO328_PM_CARDS_ALBD.PNG in blender/tex)
#   8  ceiling pad seam (M_CkPiping) from near-black to a soft grey a little darker than the headliner
#   10 park brake: paddle body rebuilt as a flat blade (rounded-square section 20 x 14 mm, head flaring outboard, flat slanted
#      top - no cane hook); stripes / plate / screws re-seated on the new faces
#   9  LDG EMG handle: black T-grip flush in a dark pocket cut into the hump at the forward end of its slot (boolean on TQHump /
#      Pedestal / SlotSurrounds); clip = lift out of the pocket, then aft to the old pulled pose (anim_pts)
#   12 flap handle cap 28 % lower, light grey (own material; M_PedWhite stays on the markings)
#   13 TOGA buttons dark green (M_PedToga)
#   14 NWS HIGH: key + bezel 1.3x, black lens (own material); legends keep their size, label moved 2.5 mm forward
import bpy, bmesh, sys, os, json, time, traceback, hashlib, math
from mathutils import Vector, Matrix
a = sys.argv[sys.argv.index('--') + 1:]; MODE, OUTP, ITEMS, GUARD = a[0], a[1], a[2], a[3]
D = bpy.data; sc = bpy.context.scene
R = {'mode': MODE, 'items_req': ITEMS, 'items': {}, 'warn': [], 't0': time.strftime('%H:%M:%S')}
SCR = r"C:\dev\do328jet\blender"; TEX = SCR + r"\tex"
TAG = 'pm_r15'; made = []
exec(open(SCR + r"\geo_lib.py", encoding='utf-8').read())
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
def swap_slot(me, old, new):
    k = [i for i, m in enumerate(me.materials) if m and m.name == old]
    if len(k) != 1: raise RuntimeError('slot %s not unique in %s' % (old, me.name))
    me.materials[k[0]] = new
def face_verts(me, mname):
    mi = {i for i, m in enumerate(me.materials) if m and m.name == mname}
    s = set()
    for p in me.polygons:
        if p.material_index in mi: s.update(p.vertices)
    return s
dg = None
def rc(o_, d_, dist=1.5, only=None, skip=()):
    """scene ray cast, skipping click / lit twins / helpers and our own new objects"""
    global dg
    o_ = Vector(o_); d_ = Vector(d_).normalized()
    for _ in range(12):
        h = sc.ray_cast(dg, o_, d_, distance=dist)
        if not h[0]: return None
        n = h[4].name
        if (n.endswith(('_Click', '_Lit')) or n.startswith(('CUT', 'REF_', 'BP_', 'BAKE_', 'LIVE_')) or h[4].get('tag') == TAG
                or n in skip or (only and n not in only) or h[4].type != 'MESH'):
            o_ = h[1] + d_ * 0.0004; continue
        nn = h[2].normalized()
        return h[1].copy(), nn, n
    return None
def frame_z(z, hint=(0, 1, 0)):
    z = Vector(z).normalized(); x = Vector(hint) - z * z.dot(Vector(hint))
    if x.length < 1e-6: x = Vector((1, 0, 0)) - z * z.x
    x.normalize(); y = z.cross(x); return x, y, z
def M4(c, x, y, z):
    return Matrix(((x.x, y.x, z.x, c.x), (x.y, y.y, z.y, c.y), (x.z, y.z, z.z, c.z), (0, 0, 0, 1)))
def ring_pts(c, ex, ey, r, n, rib=0.0, ph=0.0):
    return [c + (ex * math.cos(ph + 2 * math.pi * k / n) + ey * math.sin(ph + 2 * math.pi * k / n)) * (r * (1.0 - rib * (k % 2))) for k in range(n)]
def replace_mesh(o, mb, sharp=35, origin=None):
    old = o.data; me = mb.mesh(o.name + '_r15', sharp=sharp, origin=origin)
    o.data = me
    if origin is not None: o.matrix_world = origin
    if old.users == 0: D.meshes.remove(old)
    return me
def new_obj(name, mb, coll, sharp=35, origin=None, **props):
    if name in D.objects: raise RuntimeError('object exists: ' + name)
    o = mb.build(name, [D.collections[coll]], sharp=sharp, origin=origin)
    for k, v in props.items(): o[k] = v
    return o
want = (lambda k: True) if ITEMS == 'all' else (lambda k, S=set(ITEMS.split(',')): k in S)

# ------------------------------------------------------------------------------------------------ 13 TOGA
def item13():
    m = D.materials['M_PedToga']; old = list(m.diffuse_color)
    m.diffuse_color = (0.02, 0.07, 0.035, 1.0); m.roughness = 0.45
    R['items']['13'] = {'M_PedToga': [old, list(m.diffuse_color)]}
# ------------------------------------------------------------------------------------------------ 8 ceiling seam
def item8():
    m = D.materials['M_CkPiping']; old = list(m.diffuse_color)
    m.diffuse_color = (0.58, 0.595, 0.61, 1.0)
    R['items']['8'] = {'M_CkPiping': [old, list(m.diffuse_color)], 'headliner': list(D.materials['M_CkHeadliner'].diffuse_color)}
# ------------------------------------------------------------------------------------------------ 14 NWS HIGH
def item14():
    o = guard('CKPT_PED_NWS'); me = o.data
    unit = face_verts(me, 'M_PedUnit'); lab = face_verts(me, 'M_LTX_PEDL')
    if unit & lab: raise RuntimeError('NWS: unit / label share verts')
    for i in unit: v = me.vertices[i]; v.co.x *= 1.3; v.co.y *= 1.3
    for i in lab: me.vertices[i].co.y += 0.0025
    me.update()
    k = guard('CKPT_PED_NWS_HIGH'); mk = k.data
    key = face_verts(mk, 'M_PedKey'); leg = face_verts(mk, 'M_LTX_CAP_W')
    sh = key & leg
    for i in key - leg: v = mk.vertices[i]; v.co.x *= 1.3; v.co.y *= 1.3
    mk.update()
    lens = new_mat('M_PedNwsLens', 'M_PedKey', (0.012, 0.012, 0.013, 1.0), rough=0.22)
    swap_slot(mk, 'M_PedKey', lens)
    o['pm_r15'] = 'r15_item14'; k['pm_r15'] = 'r15_item14'
    R['items']['14'] = {'unit_v': len(unit), 'label_v': len(lab), 'key_v': len(key - leg), 'shared': len(sh), 'md5': [md5_mesh(me), md5_mesh(mk)]}
# ------------------------------------------------------------------------------------------------ 12 flap cap
def item12():
    o = guard('CKPT_PED_FLAP'); me = o.data; n = 0
    for v in me.vertices:
        if v.co.z >= 0.1275: v.co.z = 0.128 + (v.co.z - 0.128) * 0.72; n += 1
    me.update()
    cap = new_mat('M_PedFlapCap', 'M_PedWhite', (0.48, 0.485, 0.49, 1.0), rough=0.45)
    swap_slot(me, 'M_PedWhite', cap); o['pm_r15'] = 'r15_item12'
    R['items']['12'] = {'moved': n, 'cap_top_z': round(max(v.co.z for v in me.vertices), 5), 'md5': md5_mesh(me)}
# ------------------------------------------------------------------------------------------------ 10 park brake
PB = dict(K=32, P=8.0, yc=0.002, B=0.007, A0=0.010, flare=0.0025, lean=0.012, zl=0.178, zt=0.247, slant=-0.2)
OLD = dict(p=3.26, A=0.010, B=0.0159, cx=0.004, cy=0.010)
def se(t, p):                                      # superellipse half-extent factor across at normalised offset t
    t = min(abs(t), 0.9999); return (1.0 - t ** p) ** (1.0 / p)
def pb_s(z): return min(1.0, max(0.0, (z - PB['zl']) / (PB['zt'] - PB['zl'])))
def pb_xc(z): return 0.004 + PB['lean'] * pb_s(z) ** 2
def pb_A(z): return PB['A0'] + PB['flare'] * pb_s(z) ** 2
def item10():
    o = guard('CKPT_PED_PBRAKE'); me = o.data
    mi = [i for i, m in enumerate(me.materials) if m.name == 'M_PedPBrake'][0]
    bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
    if len(bm.verts) != 2066: raise RuntimeError('PBRAKE vert count')
    co = [v.co.copy() for v in bm.verts]
    # --- decals re-seated (indices from the component scan 2026-10-23)
    K, P, yc, B = PB['K'], PB['P'], PB['yc'], PB['B']
    dmin = 9
    for i in range(1794, 1904):                    # 5 yellow stripes on the aft (-y) face
        x, y, z = co[i]; u = x - OLD['cx']
        ys_old = OLD['cy'] - OLD['B'] * se(u / OLD['A'], OLD['p']); d = ys_old - y; dmin = min(dmin, d)
        ys_new = yc - B * se((x - pb_xc(z)) / pb_A(z), P)
        bm.verts[i].co.y = ys_new - max(d, 0.0005)
    R_strip = round(dmin * 1000, 2)
    def xs_old(y): return OLD['cx'] - OLD['A'] * se((y - OLD['cy']) / OLD['B'], OLD['p'])
    def xs_new(y, z): return pb_xc(z) - pb_A(z) * se((y - yc) / B, P)
    pd = []
    for i in range(1904, 1922):                    # stadium plate (inboard face)
        x, y, z = co[i]; d = xs_old(y) - x; pd.append(d)
        y2 = yc + (y - 0.0125) * 0.55
        bm.verts[i].co.y = y2; bm.verts[i].co.x = xs_new(y2, z) - max(d, 0.0005)
    dx = (xs_new(yc, 0.14) - max(min(pd), 0.0005)) - (xs_old(0.0125) - min(pd))
    for i in range(1922, 1994):                    # screw heads + cross slots: rigid move with the plate centre
        bm.verts[i].co.y += yc - 0.0125; bm.verts[i].co.x += dx
    # --- new blade body
    old_body = [bm.verts[i] for i in range(0, 1794)]
    bmesh.ops.delete(bm, geom=old_body, context='VERTS'); bm.verts.ensure_lookup_table()
    zt = PB['zt']
    st = [(0.1120, 0.50, 0.64), (0.1130, 0.80, 0.886), (0.1145, 0.95, 0.986), (0.1165, 1.0, 1.0)]
    z = 0.120
    while z < zt - 0.0045: st.append((z, 1.0, 1.0)); z += 0.004
    st.append((zt - 0.0016, 1.0, 1.0)); st.append((zt, None, None))
    rings = []
    for zz, fa, fb in st:
        A = pb_A(min(zz, zt)); xc = pb_xc(min(zz, zt))
        if fa is None: Aa, Bb = A - 0.0012, B - 0.0012
        else: Aa, Bb = A * fa, B * fb
        w = min(1.0, max(0.0, (zz - (zt - 0.012)) / 0.012)); w = w * w * (3 - 2 * w)
        ring = []
        for k in range(K):
            ph = 2 * math.pi * k / K; c, s = math.cos(ph), math.sin(ph)
            x = xc + Aa * math.copysign(abs(c) ** (2 / P), c); y = yc + Bb * math.copysign(abs(s) ** (2 / P), s)
            ring.append(bm.verts.new((x, y, zz + PB['slant'] * (x - xc) * w)))
        rings.append(ring)
    nf = []
    for r0, r1 in zip(rings[:-1], rings[1:]):
        for k in range(K):
            f = bm.faces.new((r0[k], r0[(k + 1) % K], r1[(k + 1) % K], r1[k])); f.material_index = mi; f.smooth = True; nf.append(f)
    bc = bm.verts.new((0.004, yc, 0.1117))
    for k in range(K):
        f = bm.faces.new((rings[0][(k + 1) % K], rings[0][k], bc)); f.material_index = mi; f.smooth = True; nf.append(f)
    top = bm.faces.new(rings[-1]); top.material_index = mi; top.smooth = False; nf.append(top)
    bmesh.ops.recalc_face_normals(bm, faces=nf)
    nset = set(nf); ns = 0
    for f in nf:
        for e in f.edges:
            if len(e.link_faces) == 2 and all(g in nset for g in e.link_faces):
                sh = e.link_faces[0].normal.angle(e.link_faces[1].normal, 0) > math.radians(35)
                e.smooth = not sh; ns += sh
    bm.to_mesh(me); bm.free(); me.update(); o['pm_r15'] = 'r15_item10'
    o['detail'] = ('Parking brake handle v6 (r15, photo-match item 10): polished stem and metal ferrule, dark grey flat paddle 20 mm wide x '
                   '14 mm fore-aft (rounded-square section), head flaring outboard to 25 mm with a flat slanted top; five yellow stripes on '
                   'the aft face, stadium plate with two cross-head screws on the inboard face')
    R['items']['10'] = {'rings': len(rings), 'nv': len(me.vertices), 'sharp_new': ns, 'stripe_dmin_mm': R_strip, 'plate_d_mm': [round(min(pd) * 1000, 2), round(max(pd) * 1000, 2)],
                        'screw_dx_mm': round(dx * 1000, 2), 'md5': md5_mesh(me), 'bb': [[round(min(v.co[k] for v in me.vertices), 4) for k in range(3)], [round(max(v.co[k] for v in me.vertices), 4) for k in range(3)]]}

# ------------------------------------------------------------------------------------------------ 7 A-post cards / button / RH fitting
EYE = Vector((0.436, 4.15, 3.13))
CARD_C = [Vector((0.706, 3.642, 3.035)), Vector((0.677, 3.674, 3.084))]; BTN = Vector((0.653, 3.700, 3.126))
def post_hit(P, side):
    E = Vector((EYE.x * side, EYE.y, EYE.z)); Q = Vector((P.x * side, P.y, P.z))
    h = rc(E, Q - E, only={'CKPT_APost_L' if side > 0 else 'CKPT_APost_R'})
    if not h: raise RuntimeError('A-post ray missed %s' % (tuple(Q),))
    return h
def item7():
    for n in ('CKPT_APost_L', 'CKPT_APost_R'): guard(n)
    img = D.images.load(TEX + r"\DO328_PM_CARDS_ALBD.PNG", check_existing=True); img.colorspace_settings.name = 'sRGB'
    m = new_mat('M_PM_Cards', 'M_RWP_LensTex', (0.92, 0.9, 0.82, 1.0), rough=0.6, metal=0.0)
    for nd in m.node_tree.nodes:
        if nd.bl_idname == 'ShaderNodeTexImage': nd.image = img
    m['tex_base'] = 'DO328_PM_CARDS_ALBD.PNG'; m['tex_rough'] = 0.6
    post = D.objects['CKPT_APost_L']; inv = post.matrix_world.inverted()
    h1, n1, _ = post_hit(CARD_C[0], 1); h2, n2, _ = post_hit(CARD_C[1], 1)
    up = (h2 - h1); n = (n1 + n2).normalized(); up = (up - n * up.dot(n)).normalized(); rt = up.cross(n)
    CW, CH = 0.0506, 0.0644                                            # 1.15 x the first cut (photo: the cards fill most of the post width)
    h2, n2, _ = post_hit(h1 + up * (CH + 0.007), 1)                    # upper card one card height + 7 mm above the lower one
    V = []; F = []; UV = []; miss = 0; offs = []
    TU = [(6 / 512, 250 / 512), (262 / 512, 506 / 512)]; TV = (1 - 360 / 512, 1 - 50 / 512)
    for ci, (hc, nc) in enumerate(((h1, n1), (h2, n2))):
        NI, NJ = 6, 8; base = len(V)
        for j in range(NJ + 1):
            for i in range(NI + 1):
                aa = (i / NI - 0.5) * CW; bb = (j / NJ - 0.5) * CH
                p0 = hc + rt * aa + up * bb
                ok, loc, nor, idx = post.ray_cast(inv @ (p0 + nc * 0.02), (inv.to_3x3() @ (-nc)).normalized(), distance=0.06)
                if ok:
                    w = post.matrix_world @ loc; wn = (post.matrix_world.to_3x3() @ nor).normalized()
                    if wn.dot(nc) < 0: wn = -wn
                    V.append(w + wn * 0.0006); offs.append((p0 - w).dot(nc))
                else:
                    V.append(p0 + nc * 0.0006); miss += 1
                UV.append((TU[ci][0] + (TU[ci][1] - TU[ci][0]) * i / NI, TV[0] + (TV[1] - TV[0]) * j / NJ))
        for j in range(NJ):
            for i in range(NI):
                a0 = base + j * (NI + 1) + i; F.append((a0, a0 + 1, a0 + NI + 2, a0 + NI + 1))
    mb = MB(); mb.add((V, F), m, smooth=True)
    oc = new_obj('CKPT_APost_L_Cards', mb, 'INT_Cockpit', sharp=0)
    if oc.data.polygons[0].normal.dot(n) < 0: oc.data.flip_normals()
    uvl = oc.data.uv_layers.new(name='UVMap')
    for poly in oc.data.polygons:
        for li in poly.loop_indices:
            uvl.data[li].uv = UV[oc.data.loops[li].vertex_index]
    oc['detail'] = 'Two compass-correction cards on the LH A-post lining (r15 item 7, in-flight photo): generic tables, no registration'
    # button (LH) and round fitting (RH)
    hb, nb_, _ = post_hit(h2 + up * (CH / 2 + 0.025), 1); x, y, z = frame_z(nb_)
    mb = MB(); mb.add(disc(hb - nb_ * 0.001, nb_, 0.0062, 0.0028, seg=32), D.materials['M_PedUnit'])
    mb.add(disc(hb + nb_ * 0.0018, nb_, 0.0042, 0.0030, seg=32), D.materials['M_PedLever'])
    ob = new_obj('CKPT_APost_L_Btn', mb, 'INT_Cockpit', sharp=40)
    ob['detail'] = 'Small round push-button above the compass cards on the LH A-post (r15 item 7, in-flight photo); function unknown - static'
    hr, nr, _ = post_hit(hb, -1)
    fit = new_mat('M_PM_Fitting', None, (0.30, 0.30, 0.31, 1.0), rough=0.5, metal=0.0)
    mb = MB(); mb.add(disc(hr - nr * 0.001, nr, 0.0070, 0.0035, seg=32), fit); mb.add(disc(hr + nr * 0.0025, nr, 0.0045, 0.0012, seg=32), D.materials['M_PedUnit'])
    of = new_obj('CKPT_APost_R_Fit', mb, 'INT_Cockpit', sharp=40)
    of['detail'] = 'Small round fitting on the RH A-post lining (r15 item 7, mirrors the LH button) - static'
    R['items']['7'] = {'cards_v': len(V), 'miss': miss, 'off_mm': [round(min(offs) * 1000, 1), round(max(offs) * 1000, 1)] if offs else None,
                       'c1': [round(c, 4) for c in h1], 'c2': [round(c, 4) for c in h2], 'btn': [round(c, 4) for c in hb], 'fit': [round(c, 4) for c in hr],
                       'up': [round(c, 3) for c in up], 'n': [round(c, 3) for c in n]}

# ------------------------------------------------------------------------------------------------ 6 reading lights
def disc(c, n, r, t, seg=32):
    c = Vector(c); n = Vector(n).normalized(); return cyl(c, c + n * t, r, seg)
def item6():
    out = {}
    blk = new_mat('M_PM_SpotBlack', None, (0.03, 0.03, 0.032, 1.0), rough=0.45, metal=0.0)
    for s, sd in ((1, 'L'), (-1, 'R')):
        objs = {k: guard('CKPT_ReadLt_%s%s' % (sd, k)) for k in ('', '_Knob', '_Lit', '_Click')}
        h = rc(Vector((s * 0.60, 4.00, 3.20)), (0, 0, 1), only={'CKPT_CeilPad_%s' % sd})
        if not h: raise RuntimeError('reading light %s: no ceiling' % sd)
        hp, hn, _ = h
        if hn.z > 0: hn = -hn
        ex, ey, ez = frame_z(hn, (0, 1, 0))                     # ex ~ aft along the ceiling, ez into the cabin
        tgt = Vector((s * 0.44, 3.98, 2.58))                    # pilot's lap (as v0.43)
        # bulge: half-ellipsoid 84 x 68 mm, 24 mm proud, base sunk 3 mm
        aa, bb, hh = 0.042, 0.034, 0.024; NR, NS = 9, 40; rings = []
        for i in range(NR):
            th = (math.pi / 2) * i / (NR - 1) * 0.985
            rings.append([hp + ex * (aa * math.cos(th) * math.cos(2 * math.pi * k / NS)) + ey * (bb * math.cos(th) * math.sin(2 * math.pi * k / NS)) + ez * (hh * math.sin(th) - 0.003) for k in range(NS)])
        Vb, Fb = loop_tube(rings, cap0=False, cap1=True)
        # spot: ribbed barrel along the aim, base inside the bulge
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
        objs['_Knob']['detail'] = ('reading light %s: black ribbed spot = ON/OFF DIM knob (RZ about the spot axis), L:DO328_RDL_%s 0..100 '
                                   '(r15 item 6: moved under a ceiling bulge near the outboard edge, in-flight photo)' % (sd, sd))
        mbh = MB(); mbh.add((Vb, Fb), D.materials['M_CkHeadliner'], smooth=True)
        lc = pc + ax * (L1 - 0.0025)
        mbh.add(disc(lc - ax * 0.0006, ax, RB * 0.80, 0.0004, seg=40), D.materials['M_GS_FloodLens'])
        replace_mesh(objs[''], mbh, sharp=40)
        objs['']['detail'] = 'reading light %s (TMJ Lights Fig. 5 %s): soft headliner bulge with a ribbed black spot, near the outboard ceiling edge aft of the A-post top (r15 item 6, in-flight photo)' % (sd, '2LR' if s > 0 else '3LR')
        ml = MB().add(disc(lc - ax * 0.0002 + ax * 0.0001, ax, RB * 0.78, 0.0003, seg=40), D.materials['M_OH_LitW'])
        replace_mesh(objs['_Lit'], ml, sharp=0)
        mc = MB().add(cyl(pc - ax * 0.004, pc + ax * (L1 + 0.004), 0.022, 24), D.materials['M_OH_Click'])
        replace_mesh(objs['_Click'], mc, sharp=0)
        for o in objs.values(): o['pm_r15'] = 'r15_item6'
        lp = lc + ax * 0.004
        d = tgt - lp; hd = math.degrees(math.atan2(d.x, -d.y)); pt = math.degrees(math.atan2(d.z, math.hypot(d.x, d.y)))
        out[sd] = {'hit': [round(c, 4) for c in hp], 'n': [round(c, 3) for c in hn], 'axis': [round(c, 3) for c in ax], 'light_p_sta_bl_wl': [round(lp.y, 3), round(lp.x, 3), round(lp.z, 3)],
                   'rot': '%.0f,0,%.0f' % (pt, hd), 'local_pos': '%.3f, %.3f, %.3f' % ((9.887 - lp.y) / 0.3048, -lp.x / 0.3048, (lp.z - 2.5) / 0.3048)}
    R['items']['6'] = out

# ------------------------------------------------------------------------------------------------ 5 sun visors
def item5():
    tint = new_mat('M_VisorTint', None, (0.12, 0.30, 0.85, 0.45), rough=0.15, metal=0.0)
    for nd in tint.node_tree.nodes:                                # preview renders: node alpha as the export (viewport) alpha
        if nd.bl_idname == 'ShaderNodeBsdfPrincipled': nd.inputs['Alpha'].default_value = 0.45
    try: tint.surface_render_method = 'BLENDED'
    except Exception: pass
    blk = D.materials.get('M_PM_SpotBlack') or new_mat('M_PM_SpotBlack', None, (0.03, 0.03, 0.032, 1.0), rough=0.45, metal=0.0)
    import numpy as np
    out = {}
    for s, sd in ((1, 'L'), (-1, 'R')):
        rail = guard('CKPT_VisorRail_%s' % sd)
        SK = {'CKPT_ReadLt_%s' % sd, 'CKPT_ReadLt_%s_Knob' % sd}
        GL = []
        for y in (4.04, 4.10, 4.16, 4.22, 4.28):                   # side glass hits under the window head
            for k in range(50):
                h = rc(Vector((s * 0.55, y, 3.00 + 0.005 * k)), (s, 0, 0), skip=SK)
                if h and h[2] == 'GLASS_Cockpit': GL.append(h[0])
        c = sum(GL, Vector()) / len(GL)
        M_ = np.array([tuple(p - c) for p in GL]); _, _, vt = np.linalg.svd(M_, full_matrices=False); n = Vector(vt[2])
        if n.x * s > 0: n = -n                                     # into the cabin
        # rail section at the visor's forward edge: the panel hangs just under / inboard of the rail, parallel to the side glass
        RV = [v.co for v in rail.data.vertices]
        sel = [v for v in RV if abs(v.y - 4.07) < 0.012]
        if not sel: raise RuntimeError('visor %s: no rail at STA 4.07' % sd)
        x_in = min(v.x for v in sel) if s > 0 else max(v.x for v in sel); zb = min(v.z for v in sel)
        rcen = sum(sel, Vector()) / len(sel)
        Q = Vector((x_in - s * 0.004, 4.07, zb - 0.010))
        off = (Q - c).dot(n)
        ea = Vector((0, 1, 0)) - n * n.y; ea.normalize(); ed = n.cross(ea)
        if ed.z > 0: ed = -ed
        TF = Q + ea * (4.05 - Q.y) / max(ea.y, 1e-6)
        LEN, HT = 0.24, 0.17
        P = fillet(ccw([(0, 0), (LEN, 0), (LEN, HT), (0, HT)]), 0.022, 4)
        fm = frame_map(TF, ea, ed, n)
        mbp = MB(); mbp.add(pillow(P, 0.004, 0.0015, fm), tint, smooth=True)
        clr = []
        for (aa, bb) in ((0, 0), (LEN, 0), (LEN, HT), (0, HT), (LEN / 2, HT / 2), (LEN / 2, 0)):
            q = fm(aa, bb, 0.002)
            row = []
            for dv in (n, -n, -ed):
                h = rc(q, dv, dist=0.5, skip=SK); row.append(round((h[0] - q).length * 1000, 1) if h else None)
            clr.append(row)
        # pivot knob at the top-forward corner (axis = panel normal, into the cabin), short arm up to a carriage on the rail
        kc = fm(0.020, 0.020, 0.004)
        mbm = MB()
        kr = [ring_pts(kc + n * t, ea, ed, 0.021, 48, rib=0.06) for t in (0.0, 0.016)]
        kf = ring_pts(kc + n * 0.019, ea, ed, 0.019, 48)
        mbm.add(loop_tube(kr + [kf], cap0=True, cap1=True), blk, smooth=False)
        mbm.add(box(kc + n * 0.0193 + ed * (-0.011), ea, ed, n, 0.0012, 0.0055, 0.0004), D.materials['M_OH_KnobLine'])
        mbm.add(disc(kc - n * 0.0042, n, 0.012, 0.0042, seg=24), blk)
        rt = Vector((0.53, 0.84, 0.10)); rt.x *= s; rt.normalize()
        car = Vector((rcen.x, rcen.y, zb - 0.006))
        mbm.add(box(car, rt, Vector((0, 0, 1)).cross(rt).normalized(), Vector((0, 0, 1)), 0.016, 0.008, 0.006), blk)
        a0 = car - Vector((0, 0, 0.004)); a1 = kc + n * 0.008
        mbm.add(tube([a0, a0 + (a1 - a0) * 0.5, a1], 0.0045, 12), blk, smooth=True)
        arm = (a1 - a0); arm_hit = rc(a0 + arm.normalized() * 0.004, arm, dist=max(arm.length - 0.008, 0.001), skip=SK)
        ov = new_obj('CKPT_Visor_%s' % sd, mbp, 'INT_Cockpit', sharp=0)
        ov['detail'] = 'Sun visor %s (r15 item 5, the author: "blue see-through on a pivot on the track"): tinted panel deployed beside the pilot at the side window as in the in-flight photo - static' % sd
        om = new_obj('CKPT_Visor_%s_Mount' % sd, mbm, 'INT_Cockpit', sharp=40)
        om['detail'] = 'Sun visor %s pivot: ribbed black knob, short arm and carriage on the visor rail (r15 item 5) - static' % sd
        out[sd] = {'n': [round(x, 3) for x in n], 'glass_off_mm': round(off * 1000, 1), 'TF': [round(x, 4) for x in TF], 'clear_mm(+n,-n,up)': clr,
                   'knob': [round(x, 4) for x in kc], 'carriage': [round(x, 4) for x in car], 'arm_mm': round(arm.length * 1000, 1), 'arm_hit': arm_hit[2] if arm_hit else None}
    R['items']['5'] = out

# ------------------------------------------------------------------------------------------------ 9 LDG EMG handle flush in a pocket
LDG = dict(AS=123.0, RS=0.0995, HX=0.034, HY=0.010, HZ=0.005, LIFT=0.0195, PULL=21.7, A0=116.0, A1=130.0, RF=0.0905, RT=0.118, PX=0.038)
def item9():
    o = guard('CKPT_PED_LDGEMG'); me = o.data
    tg = {n: guard(n) for n in ('CKPT_PED_TQHump', 'CKPT_Pedestal', 'CKPT_PED_SlotSurrounds')}
    if o.rotation_mode != 'XYZ' or abs(o.rotation_euler.y) > 1e-6 or abs(abs(o.rotation_euler.z) - math.pi) > 1e-4 or o.parent: raise RuntimeError('LDGEMG frame')
    O = o.matrix_world.translation.copy(); L = LDG
    # --- new lever mesh (local: x lateral, y tangential, z radial; grip centre on +z at RS)
    grip = D.materials['M_PedLever']                                     # black (the author 10-23: "Black is good for ldg emg")
    red = D.materials['M_PedRed']; lev = D.materials['M_PedLever']
    mb = MB()
    rbox(mb, (0, 0, L['RS']), (1, 0, 0), (0, 1, 0), (0, 0, 1), L['HX'], L['HY'], L['HZ'], grip, r=0.0015)
    mb.add(box((0, 0, L['RS'] - L['HZ'] - 0.015), (1, 0, 0), (0, 1, 0), (0, 0, 1), 0.003, 0.003, 0.015), lev)
    ztop = L['RS'] + L['HZ'] + 0.0005
    ri = [i for i, m in enumerate(me.materials) if m.name == 'M_PedRed']
    gV = []; gF = []; vm = {}
    for poly in me.polygons:
        if poly.material_index not in ri: continue
        cs = [me.vertices[k].co for k in poly.vertices]
        if min(c.z for c in cs) < 0.1240: continue                    # top-face glyphs only (aft-face stripes dropped)
        f = []
        for k in poly.vertices:
            if k not in vm:
                c = me.vertices[k].co; sh = -0.0143 if c.x < 0 else 0.0149
                vm[k] = len(gV); gV.append((c.x + sh, c.y + 0.002, ztop))
            f.append(vm[k])
        gF.append(tuple(f))
    mb.add((gV, gF), red)
    for k in range(5):                                                  # slanted red stripes between LDG and EMG
        x0 = -0.0115 + k * 0.0052; w = 0.0026; sl = 0.0035
        mb.add(([(x0 - sl, -0.0075, ztop), (x0 + w - sl, -0.0075, ztop), (x0 + w + sl, 0.0075, ztop), (x0 + sl, 0.0075, ztop)], [(0, 1, 2, 3)]), red)
    me_new = replace_mesh(o, mb, sharp=35)
    bm = bmesh.new(); bm.from_mesh(me_new); bm.normal_update(); nfl = 0
    rix = [i for i, m in enumerate(me_new.materials) if m.name == 'M_PedRed']
    for f in bm.faces:                                                   # red decals face out of the grip top (+z)
        if f.material_index in rix and f.normal.z < 0: f.normal_flip(); nfl += 1
    bm.to_mesh(me_new); bm.free(); me_new.update()
    rx_old = o.rotation_euler.x
    rx = math.atan2(math.cos(math.radians(L['AS'])), math.sin(math.radians(L['AS'])))
    o.rotation_euler = (rx, 0.0, math.pi)
    o['anim_pts'] = [0.0, 0.0, 0.0, 35.0, 0.0, L['LIFT'], 100.0, L['PULL'], L['LIFT']]
    o['positions'] = 'stowed %.1f flush in its pocket (r15) / lifted %.1f mm (f35) / pulled %.1f deg' % (math.degrees(rx), L['LIFT'] * 1000, math.degrees(rx) + L['PULL'])
    o['clip_keys'] = 'f0 %.1f deg / f35 %.1f deg +%.1f mm / f100 %.1f deg +%.1f mm' % (math.degrees(rx), math.degrees(rx), L['LIFT'] * 1000, math.degrees(rx) + L['PULL'], L['LIFT'] * 1000)
    o['rest'] = '%.1f deg' % math.degrees(rx)
    o['detail'] = ('Landing gear emergency extension handle (LDG EMG), r15 item 9 (the author: "the handle sits in a recess so it\'s flush with the '
                   'pedestal"; colour handout layout, black per the author): black T-grip 68 x 20 mm with red LDG / EMG lettering and slanted red stripes on top, stowed flush '
                   'in a dark pocket at the forward end of its slot; pull = lift 19.5 mm out of the pocket, then aft 21.7 deg to the old pulled pose')
    o['pm_r15'] = 'r15_item9'
    bpy.context.view_layer.update()
    # --- pocket cutter (closed annular sector about the pivot axis) and booleans
    def P(x, r, a):
        a = math.radians(a); return Vector((x, O.y + r * math.cos(a), O.z + r * math.sin(a)))
    NA = 15; AA = [L['A0'] + (L['A1'] - L['A0']) * k / (NA - 1) for k in range(NA)]
    V = []; F = []
    for a in AA:
        V += [P(O.x - L['PX'], L['RF'], a), P(O.x + L['PX'], L['RF'], a), P(O.x + L['PX'], L['RT'], a), P(O.x - L['PX'], L['RT'], a)]
    for k in range(NA - 1):
        b0 = 4 * k; b1 = 4 * (k + 1)
        for j in range(4): F.append((b0 + j, b0 + (j + 1) % 4, b1 + (j + 1) % 4, b1 + j))
    F.append((0, 1, 2, 3)); F.append((4 * (NA - 1) + 3, 4 * (NA - 1) + 2, 4 * (NA - 1) + 1, 4 * (NA - 1)))
    cme = D.meshes.new('R15_LDG_CUT'); cme.from_pydata([tuple(v) for v in V], [], F); cme.update()
    bm = bmesh.new(); bm.from_mesh(cme); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(cme); bm.free()
    cut = D.objects.new('R15_LDG_CUT', cme); sc.collection.objects.link(cut); cut.hide_render = True
    bres = {}
    for n, t in tg.items():
        if len(t.modifiers): raise RuntimeError(n + ': has modifiers')
        nv0, nf0 = len(t.data.vertices), len(t.data.polygons)
        md = t.modifiers.new('r15cut', 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.object = cut; md.solver = 'EXACT'
        try: md.use_hole_tolerant = True
        except Exception: pass
        bpy.context.view_layer.update(); dgx = bpy.context.evaluated_depsgraph_get()
        nm = D.meshes.new_from_object(t.evaluated_get(dgx))
        t.modifiers.remove(md); old = t.data
        for k in old.keys(): nm[k] = old[k]
        nm.name = old.name + '_r15'; t.data = nm
        if old.users == 0: D.meshes.remove(old)
        t['pm_r15'] = 'r15_item9_pocket'
        bres[n] = [nv0, nf0, len(nm.vertices), len(nm.polygons), md5_mesh(nm)]
    D.objects.remove(cut, do_unlink=True); D.meshes.remove(cme)
    # --- dark liner (floor + four walls, faces into the pocket)
    pk = new_mat('M_PedPocket', None, (0.025, 0.035, 0.08, 1.0), rough=0.6, metal=0.0)
    e = 0.0002; rf = L['RF'] + e; rtop = 0.1050; xa, xb = O.x - L['PX'] + e, O.x + L['PX'] - e; a0, a1 = L['A0'] + 0.1, L['A1'] - 0.1
    AA = [a0 + (a1 - a0) * k / (NA - 1) for k in range(NA)]
    V = []; F = []
    def add(q):
        V.append(tuple(q)); return len(V) - 1
    fl = [(add(P(xa, rf, a)), add(P(xb, rf, a))) for a in AA]
    for k in range(NA - 1): F.append((fl[k][0], fl[k][1], fl[k + 1][1], fl[k + 1][0]))
    for x in (xa, xb):
        col = [(add(P(x, rf, a)), add(P(x, rtop, a))) for a in AA]
        for k in range(NA - 1): F.append((col[k][0], col[k + 1][0], col[k + 1][1], col[k][1]))
    for a in (a0, a1):
        F.append((add(P(xa, rf, a)), add(P(xb, rf, a)), add(P(xb, rtop, a)), add(P(xa, rtop, a))))
    lme = D.meshes.new('CKPT_PED_LDGEMG_Pocket'); lme.from_pydata(V, [], F); lme.update(); lme.materials.append(pk)
    cen = P(O.x, (rf + rtop) / 2, (a0 + a1) / 2); nflip = 0
    bm = bmesh.new(); bm.from_mesh(lme); bm.normal_update()
    for f in bm.faces:
        if f.normal.dot(cen - f.calc_center_median()) < 0: f.normal_flip(); nflip += 1
    bm.to_mesh(lme); bm.free()
    lo = D.objects.new('CKPT_PED_LDGEMG_Pocket', lme); D.collections['INT_Pedestal'].objects.link(lo)
    lo['tag'] = TAG; made.append(lo.name)
    lo['detail'] = 'Dark liner of the LDG EMG handle pocket (r15 item 9): floor and walls of the recess cut into the hump / pedestal / slot surround'
    # --- clearance along the clip (as msfs_export RXP: W0 @ Rx(deg) @ T(0, 0, lift))
    W0 = o.matrix_world.copy(); K = o['anim_pts']; K = [(K[i], K[i + 1], K[i + 2]) for i in range(0, len(K), 3)]
    def pw(f, j):
        for a_, b_ in zip(K[:-1], K[1:]):
            if f <= b_[0]: return a_[j] + (b_[j] - a_[j]) * (f - a_[0]) / max(1e-9, b_[0] - a_[0])
        return K[-1][j]
    def allowed(w):
        d = w - O; r = math.hypot(d.y, d.z); a = math.degrees(math.atan2(d.z, d.y))
        if a > L['A1']: return r - 0.1075
        if a >= L['A0']: return r - L['RF']
        return r - 0.1052
    corners = [Vector((sx * L['HX'], sy * L['HY'], L['RS'] + sz * L['HZ'])) for sx in (-1, 1) for sy in (-1, 0, 1) for sz in (-1, 1)]
    worst = (9, None)
    for f in range(0, 101, 5):
        Mf = W0 @ Matrix.Rotation(math.radians(pw(f, 1)), 4, 'X') @ Matrix.Translation((0, 0, pw(f, 2)))
        for c_ in corners:
            m = allowed(Mf @ c_)
            if m < worst[0]: worst = (m, f)
    R['items']['9'] = {'decal_flips': nfl, 'rx_old_deg': round(math.degrees(rx_old), 2), 'rx_new_deg': round(math.degrees(rx), 2), 'glyph_v': len(gV), 'booleans [nv0,nf0,nv1,nf1,md5]': bres,
                       'liner_flipped': nflip, 'clip_min_clear_mm': [round(worst[0] * 1000, 2), worst[1]], 'md5': md5_mesh(o.data)}

try:
    sc.frame_set(0); R['base_md5'] = md5f(D.filepath)
    dg = bpy.context.evaluated_depsgraph_get()
    for k, f in (('13', item13), ('8', item8), ('14', item14), ('12', item12), ('10', item10), ('7', item7), ('6', item6), ('5', item5), ('9', item9)):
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
json.dump(R, open(OUTP + '.json', 'w'), indent=1); print('R15_DONE', R.get('ok'), R.get('err', '')[-300:])
