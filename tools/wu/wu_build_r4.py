# r4 2026-11-18 night: drain mast moved to STA 10.68 + blade shape (the author's photos IMG_9512 / 9513); fittings unchanged from r1.
# DO328JET wing-underside pass r1 (2026-11-18, the author: "You can begin on wing now" / "As high detail as possible :) I expect simmers to be
# looking out of the window a lot").  NEW objects only - every existing object is left untouched (fingerprint check):
#  * WING_LowerFittings_L / _R (WINGS set): flush lower-skin fittings measured on the N100UJ underside photo through a solved camera
#    (cloud solve_n1.py: 16 landmarks, rms 6.4 px; both wings agree within 3-5 cm) - a spanwise row of four near the rear spar
#    (BL 5.33 / 5.81 / 6.97 / 7.95) and a chordwise group of three just outboard of the pylon (BL 4.05).  Identity INFERRED: fuel drain
#    valves / water drains (TMJ Fuel 3.2.3 names drain valves at the tank low points; positions are not in the TMJ).  Shape = square
#    plate 50 mm with four screws and a dark centre valve (photo: dark squares with a 4-dot cross), 1.0 mm proud.
#    UVs: plate = the wing skin's own UV right under it (livery colour carries on); valve + screws = a black de-icer boot texel.
#  * PYL_DrainMast_L / _R (NACELLES set): small drain mast under the pylon aft fairing just aft of the nozzle (cabin-window photos; position
#    ESTIMATED STA 10.45 on the fairing keel), flange + swept tube.  UVs: flange = pylon skin under it, tube = the nacelle's dark texel.
# Background on the main, the main is never saved:  blender -b <main> --python wu_build.py -- <out.blend> <report.json>
import bpy, bmesh, sys, os, json, math, hashlib, time, traceback
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index('--') + 1:]; OUT, REP = a[0], a[1]
R = {'main': bpy.data.filepath, 't0': time.strftime('%Y-%m-%d %H:%M:%S'), 'problems': [], 'rev': 'r4'}
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 22), b''): h.update(ch)
    return h.hexdigest()
def fp(ob):
    if ob.type != 'MESH': return None
    m = ob.data; c = np.zeros(len(m.vertices) * 3, np.float32); m.vertices.foreach_get('co', c)
    h = hashlib.md5(c.tobytes() + np.array(ob.matrix_world, np.float32).tobytes())
    for l in m.uv_layers:
        u = np.zeros(len(m.loops) * 2, np.float32); l.data.foreach_get('uv', u); h.update(u.tobytes())
    return h.hexdigest()[:12]
FITS = [('F1', 5.33, 10.18), ('F2', 5.81, 10.39), ('F3', 6.97, 10.31), ('F4', 7.95, 10.30), ('C1a', 4.05, 10.03), ('C1b', 4.05, 10.20), ('C1c', 4.05, 10.34)]
MAST = (3.555, 10.68)   # r4: measured on the author's IMG_9512 / IMG_9513 (keel between the nozzle-exit top 10.300 and the fairing split 10.896, perspective-corrected: 0.37 of the way forward from the split -> 10.68 +- ~0.03)
try:
    R['main_md5'] = md5(bpy.data.filepath)
    sc = bpy.context.scene; sc.frame_set(0); dg = bpy.context.evaluated_depsgraph_get()
    before = {o.name: fp(o) for o in bpy.data.objects}
    def bvh_of(name):
        o = bpy.data.objects[name]; ev = o.evaluated_get(dg); me = ev.to_mesh(); bm = bmesh.new(); bm.from_mesh(me); bm.transform(o.matrix_world)
        bm.faces.ensure_lookup_table(); bv = BVHTree.FromBMesh(bm)
        uvl = bm.loops.layers.uv.get('UV_TEX'); return o, bm, bv, uvl, ev
    def uv_at(bm, uvl, fi, p):
        f = bm.faces[fi]; ls = list(f.loops)
        from mathutils.geometry import intersect_point_tri, barycentric_transform
        for i in range(1, len(ls) - 1):
            A, B, C = ls[0].vert.co, ls[i].vert.co, ls[i + 1].vert.co
            q = barycentric_transform(p, A, B, C, Vector((*ls[0][uvl].uv, 0)), Vector((*ls[i][uvl].uv, 0)), Vector((*ls[i + 1][uvl].uv, 0)))
            n = (B - A).cross(C - A)
            if n.length < 1e-14: continue
            # inside test via barycentrics of the projection
            pp = p - n.normalized() * (p - A).dot(n.normalized())
            v0, v1, v2 = B - A, C - A, pp - A; d00, d01, d11, d20, d21 = v0.dot(v0), v0.dot(v1), v1.dot(v1), v2.dot(v0), v2.dot(v1)
            den = d00 * d11 - d01 * d01
            if abs(den) < 1e-18: continue
            bb = (d11 * d20 - d01 * d21) / den; cc = (d00 * d21 - d01 * d20) / den
            if bb >= -1e-4 and cc >= -1e-4 and bb + cc <= 1 + 1e-4: return (q.x, q.y)
        A, B, C = ls[0].vert.co, ls[1].vert.co, ls[2].vert.co
        q = barycentric_transform(p, A, B, C, Vector((*ls[0][uvl].uv, 0)), Vector((*ls[1][uvl].uv, 0)), Vector((*ls[2][uvl].uv, 0))); return (q.x, q.y)
    # black boot texel (WINGS set): a WING_DeiceBoot_R face centroid picked in the cloud on the deployed WNG maps - ALBD (33,33,35),
    # uniform over 13 x 13 px at 4K; NORM flat (128,128,255); COMP rough 178, metal 0.  Checked here that the RH boot really uses it.
    wo, wbm, wbv, wuv, _ = bvh_of('WING_Main')
    BLACK = (0.17619, 0.47826)
    bu = bpy.data.objects['WING_DeiceBoot_R'].data.uv_layers['UV_TEX'].data; bb = np.zeros(len(bu) * 2, np.float32); bu.foreach_get('uv', bb)
    bb = bb.reshape(-1, 2); R['black_uv'] = BLACK; R['black_uv_nearest_boot_loop_m'] = float(np.min(np.hypot(bb[:, 0] - BLACK[0], bb[:, 1] - BLACK[1])))
    if R['black_uv_nearest_boot_loop_m'] > 0.01: R['problems'].append('black uv not on the RH boot')
    mat = bpy.data.materials.get('M_Blockout')
    col = bpy.data.collections['EXT_WingDetails']
    def plate_mesh(name, centres_uv):
        bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UV_TEX'); return bm, uvl
    def rrect(cx, cy, w, h, r, n=4):
        pts = []
        for (sx, sy, a0) in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
            ox, oy = cx + sx * (w / 2 - r), cy + sy * (h / 2 - r)
            for k in range(n + 1):
                t = math.radians(a0 + 90 * k / n); pts.append((ox + r * math.cos(t), oy + r * math.sin(t)))
        return pts
    def circ(cx, cy, r, n=16): return [(cx + r * math.cos(2 * math.pi * k / n), cy + r * math.sin(2 * math.pi * k / n)) for k in range(n)]
    for sd, sfx in ((1, '_L'), (-1, '_R')):
        bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UV_TEX'); info = []
        for lab, bl, sta in FITS:
            x = sd * bl; hit = wbv.ray_cast(Vector((x, sta, 2.0)), Vector((0, 0, 1)))
            if hit[0] is None: R['problems'].append('no skin under %s%s' % (lab, sfx)); continue
            P, Nn, fi, _ = hit
            if Nn.z > 0: Nn = -Nn
            skin_uv = uv_at(wbm, wuv, fi, P)
            # local frame: t1 along span (outboard), t2 along STA, n = skin normal (down)
            t2 = Vector((0, 1, 0)); t2 = (t2 - Nn * t2.dot(Nn)).normalized(); t1 = t2.cross(Nn).normalized()
            def W(u, v, h): return P + t1 * u + t2 * v + Nn * h
            def prism(outline, h0, h1, uv):
                n = len(outline); vb = [bm.verts.new(W(u, v, h0)) for u, v in outline]; vt = [bm.verts.new(W(u, v, h1)) for u, v in outline]
                fs = [bm.faces.new(vt)]
                for k in range(n): fs.append(bm.faces.new((vb[k], vb[(k + 1) % n], vt[(k + 1) % n], vt[k])))
                fs.append(bm.faces.new(list(reversed(vb))))
                for f in fs:
                    for l in f.loops: l[uvl].uv = uv
            prism(rrect(0, 0, 0.050, 0.050, 0.006), -0.0015, 0.0010, skin_uv)                      # plate (0.5 mm into the skin)
            prism(circ(0, 0, 0.011, 20), 0.0005, 0.0016, BLACK)                                    # valve
            for (u, v) in ((0.016, 0.016), (-0.016, 0.016), (-0.016, -0.016), (0.016, -0.016)):
                prism(circ(u, v, 0.0028, 8), 0.0005, 0.0014, BLACK)                                 # screw heads
            info.append({'fit': lab, 'P': [round(c, 4) for c in P], 'n': [round(c, 3) for c in Nn], 'skin_uv': [round(c, 5) for c in skin_uv]})
        me = bpy.data.meshes.new('WING_LowerFittings' + sfx); bm.normal_update(); bm.to_mesh(me); bm.free()
        me.materials.append(mat); ob = bpy.data.objects.new('WING_LowerFittings' + sfx, me); col.objects.link(ob)
        for p in me.polygons: p.use_smooth = False
        ob['tag'] = 'wu_r4'; ob['detail'] = ('Lower-skin fittings (fuel / water drain valves, identity INFERRED): row of four near the rear spar BL 5.33 / 5.81 / 6.97 / 7.95 '
                                             'and three at BL 4.05 (STA 10.03 / 10.20 / 10.34); N100UJ underside photo through a solved camera (both wings agree 3-5 cm). '
                                             'Plate 50 mm, four screws, dark valve; UV: skin under it / boot black.')
        R['fittings' + sfx] = info
    # ---- pylon drain masts (NACELLES)
    ecol = {1: bpy.data.collections['EXT_Engine_L'], -1: bpy.data.collections['EXT_Engine_R']}
    mnac = bpy.data.materials.get('M_NacPaint')
    for sd, sfx in ((1, '_L'), (-1, '_R')):
        po, pbm, pbv, puv, _ = bvh_of('PYL_Pylon' + sfx)
        x = sd * MAST[0]; hit = pbv.ray_cast(Vector((x, MAST[1], 1.0)), Vector((0, 0, 1)))
        if hit[0] is None: R['problems'].append('no pylon under the mast' + sfx); continue
        P, Nn, fi, _ = hit
        if Nn.z > 0: Nn = -Nn
        skin_uv = uv_at(pbm, puv, fi, P)
        # dark texel: the nacelle's existing drain mast (NAC_DoorRDetails, M_Dark faces) - first M_Dark face's first loop
        dob = bpy.data.objects['NAC_DoorRDetails' + sfx]; dme = dob.data; di = [i for i, s in enumerate(dob.material_slots) if s.material and s.material.name == 'M_Dark']
        DARK = None
        if di:
            for p in dme.polygons:
                if p.material_index == di[0]: DARK = tuple(dme.uv_layers['UV_TEX'].data[p.loop_start].uv); break
        bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UV_TEX')
        t2 = Vector((0, 1, 0)); t2 = (t2 - Nn * t2.dot(Nn)).normalized(); t1 = t2.cross(Nn).normalized()
        def W(u, v, h): return P + t1 * u + t2 * v + Nn * h
        # r4 (photos IMG_9512 / 9513): a dark swept BLADE, not a tube - root chord 50 mm, tip 22 mm, 45 mm long, thickness 10 -> 6 mm,
        # leading edge raked 30 deg aft, on a small dark base plate 52 x 26 mm; all faces = the nacelle's dark texel
        DUV = DARK if DARK else skin_uv
        outl = [(0.013 * math.cos(2 * math.pi * k / 20), 0.026 * math.sin(2 * math.pi * k / 20)) for k in range(20)]
        vb = [bm.verts.new(W(u, v, -0.002)) for u, v in outl]; vt = [bm.verts.new(W(u, v, 0.002)) for u, v in outl]
        fs = [bm.faces.new(vt)] + [bm.faces.new((vb[k], vb[(k + 1) % 20], vt[(k + 1) % 20], vt[k])) for k in range(20)] + [bm.faces.new(list(reversed(vb)))]
        rake = math.radians(30); rings = []
        for s in np.linspace(0, 0.045, 7):
            fr = s / 0.045; ch = 0.050 + (0.022 - 0.050) * fr; th = 0.010 + (0.006 - 0.010) * fr
            cy = s * math.tan(rake) + 0.25 * (0.050 - ch)          # leading edge raked aft, trailing edge nearly straight
            ring = []
            for j in range(12):
                t = 2 * math.pi * j / 12; v = 0.5 * ch * math.cos(t); u = 0.5 * th * math.sin(t) * (1.0 if math.cos(t) < 0 else 0.6)
                ring.append(bm.verts.new(W(u, cy + v, 0.002 + s)))
            rings.append(ring)
        tf = []
        for r0, r1 in zip(rings[:-1], rings[1:]):
            for j in range(12): tf.append(bm.faces.new((r0[j], r0[(j + 1) % 12], r1[(j + 1) % 12], r1[j])))
        tf.append(bm.faces.new(list(reversed(rings[-1]))))
        for f in fs + tf:
            for l in f.loops: l[uvl].uv = DUV
        me = bpy.data.meshes.new('PYL_DrainMast' + sfx); bm.normal_update(); bm.to_mesh(me); bm.free()
        me.materials.append(mnac); ob = bpy.data.objects.new('PYL_DrainMast' + sfx, me); ecol[sd].objects.link(ob)
        ob['tag'] = 'wu_r4'; ob['detail'] = 'Pylon drain mast (dark swept blade 50/22 x 45 mm) on the pylon keel at STA 10.68, measured on cabin-window photos IMG_9512 / 9513 (+- ~3 cm).'
        R['mast' + sfx] = {'P': [round(c, 4) for c in P], 'skin_uv': skin_uv, 'dark_uv': DARK}
    after = {o.name: fp(o) for o in bpy.data.objects}
    changed = [n for n in before if before[n] != after.get(n)]; new = [n for n in after if n not in before]
    R['objects_changed'] = changed; R['objects_new'] = new
    if changed: R['problems'].append('existing objects changed: %s' % changed[:10])
    bpy.ops.wm.save_as_mainfile(filepath=OUT, copy=True, compress=True, relative_remap=False)
    R['out_md5'] = md5(OUT); R['ok'] = not R['problems']
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-3000:]
json.dump(R, open(REP, 'w'), indent=1); print('WU_BUILD', R.get('ok'))
