# v1.99 candidate r1 (2026-11-19) - the author's photos 2026-11-19 (Mammoth side view, BA OY-NCM / front shot, SP cabin frames incl. IMG_9529):
#  1. PYL_DrainMast_L / _R (not frozen): the r4 swept BLADE becomes what it is - a TUBE: dark flange 66 mm conforming to the keel, tube 22 mm OD leaning
#     10 deg aft, scarf-cut end (50 mm forward side / 30 mm aft side, opening facing aft-down) with a 15 mm bore.  Position unchanged
#     (STA 10.68 on the keel): the solved cabin cameras put the current mast right on the photo's tube in IMG_9509 / 9513.
#  2. Nacelle drain BLADE (in NAC_DoorRDetails_L / _R, ext5_freeze R2 - changed on the author's request): the old short tapered blade
#     (0.087 m long, chord 0.10 -> 0.055, on the bottom centreline) is removed; new parallelogram blade 0.16 m long, chord 0.12,
#     raked 17 deg aft, NACA-0012-like 16 mm section, root 0.19 m up the inboard side of the LH nacelle (x 3.37 = ~18 deg from the
#     bottom; the RH engine is the translated copy, as every other nacelle detail), root LE STA 8.36.  Cabin cameras (4 solves) +
#     Mammoth side view + the BA front shot reconciled; ESTIMATED +-0.1 m.  Sides take the door skin's paint (livery colour; blue on the
#     BA jet), dark tip.
#  3. PYL_OutbdMarks_L / _R (NEW, NACELLES set): on the OUTBOARD pylon faces a stand-alone flush vent (a copy of the vent in the forward
#     oval, ground photos ce / taos) at STA 9.48 / WL 3.59 and the ground (earth) symbol at STA 9.69 / WL 3.55 (homographies of two
#     photos on the forward oval + the S1 jog + the 9.23 vertical seam; ESTIMATED +-0.1 m).  Vent lip = skin paint, vent + symbol dark.
# Background on the main, the main is never saved:  blender -b <main> --python v199_build.py -- <out.blend> <report.json>
import bpy, bmesh, sys, json, math, hashlib, time, traceback
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import barycentric_transform
a = sys.argv[sys.argv.index('--') + 1:]; OUT, REP = a[0], a[1]
R = {'main': bpy.data.filepath, 't0': time.strftime('%Y-%m-%d %H:%M:%S'), 'problems': [], 'rev': 'v199 r1f'}
MAST = (3.555, 10.68)
FL_R, T_RO, T_RI, T_LF, T_LA, T_LEAN, T_BORE = 0.033, 0.011, 0.0075, 0.050, 0.030, 10.0, 0.015      # r1e: flange 66 mm (photo ~2.5-3 x the tube)
BL = {'x': 3.370, 'le': 8.360, 'chord': 0.120, 'len': 0.160, 'rake': 17.0, 'thick': 0.016, 'embed': 0.008}   # r1f: tip 2.5 cm lower (both photo sets: tip ~0.11-0.13 below the nacelle bottom), chord 0.12
VENT = (9.48, 3.59); SYM = (9.69, 3.55)
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 22), b''): h.update(ch)
    return h.hexdigest()
def fp(o):
    me = o.data; h = hashlib.md5()
    c = np.zeros(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', c); h.update(c.tobytes())
    h.update(str([tuple(p.vertices) for p in me.polygons]).encode()); h.update(np.array(o.matrix_world, np.float32).tobytes())
    mi = np.zeros(len(me.polygons), np.int32); me.polygons.foreach_get('material_index', mi); h.update(mi.tobytes())
    for l in me.uv_layers:
        u = np.zeros(len(me.loops) * 2, np.float32); l.data.foreach_get('uv', u); h.update(u.tobytes())
    h.update(str([s.material.name if s.material else None for s in o.material_slots]).encode())
    return h.hexdigest()[:12]
def world_bvh(o, dg):
    ev = o.evaluated_get(dg); me = ev.to_mesh(); bm = bmesh.new(); bm.from_mesh(me); ev.to_mesh_clear(); bm.transform(o.matrix_world)
    bm.faces.ensure_lookup_table(); return bm, BVHTree.FromBMesh(bm), bm.loops.layers.uv['UV_TEX']
def uv_at(bm, uvl, fi, p):
    L = bm.faces[fi].loops; P = [l.vert.co for l in L]; U = [l[uvl].uv.to_3d() for l in L]; best = None
    for k in range(1, len(L) - 1):
        b = barycentric_transform(p, P[0], P[k], P[k + 1], U[0], U[k], U[k + 1])
        w = barycentric_transform(p, P[0], P[k], P[k + 1], Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1)))
        inside = min(w) > -1e-4
        if inside or best is None: best = (b.x, b.y)
        if inside: break
    return best
def dark_uv(o, slot_name):
    si = [i for i, s in enumerate(o.material_slots) if s.material and s.material.name == slot_name]
    for p in o.data.polygons:
        if si and p.material_index == si[0]: return tuple(o.data.uv_layers['UV_TEX'].data[p.loop_start].uv), si[0]
    return None, None
def naca(x, t): return 5 * t * (0.2969 * math.sqrt(x) - 0.1260 * x - 0.3516 * x * x + 0.2843 * x ** 3 - 0.1036 * x ** 4)
try:
    R['main_md5'] = md5(bpy.data.filepath)
    sc = bpy.context.scene; sc.frame_set(0); dg = bpy.context.evaluated_depsgraph_get()
    before = {o.name: fp(o) for o in bpy.data.objects if o.type == 'MESH'}
    DARK, _ = dark_uv(bpy.data.objects['NAC_DoorRDetails_L'], 'M_Dark'); R['dark_uv_nac'] = DARK
    if DARK is None: raise RuntimeError('no M_Dark face in NAC_DoorRDetails_L')
    # ------------------------------------------------------------------ 1. pylon drain TUBE
    for sd, sfx in ((1, '_L'), (-1, '_R')):
        ob = bpy.data.objects['PYL_DrainMast' + sfx]
        if ob.matrix_world != ob.matrix_world.Identity(4): raise RuntimeError('mast matrix not identity' + sfx)
        pbm, pbv, puv = world_bvh(bpy.data.objects['PYL_Pylon' + sfx], dg)
        hit = pbv.ray_cast(Vector((sd * MAST[0], MAST[1], 1.0)), Vector((0, 0, 1)))
        if hit[0] is None: raise RuntimeError('no pylon keel under the mast' + sfx)
        P, Nn = hit[0], hit[1].normalized()
        if Nn.z > 0: Nn = -Nn
        t2 = Vector((0, 1, 0)); t2 = (t2 - Nn * t2.dot(Nn)).normalized(); t1 = t2.cross(Nn).normalized()
        bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UV_TEX')
        def W(u, v, h): return P + t1 * u + t2 * v + Nn * h
        # r1e: the flange is a doubler that CONFORMS to the curved keel (r1d's flat disc stood off the skin at its edges)
        def skinpt(u, v):
            q = W(u, v, 0.0); h = pbv.ray_cast(q + Nn * 0.08, -Nn)
            return h[0] if h[0] is not None and (h[0] - q).length < 0.03 else q
        n = 24; RR = [[(rr * math.cos(2 * math.pi * k / n), rr * math.sin(2 * math.pi * k / n)) for k in range(n)] for rr in (0.5 * FL_R, FL_R)]
        S0 = skinpt(0, 0); S1 = [skinpt(u, v) for u, v in RR[0]]; S2 = [skinpt(u, v) for u, v in RR[1]]
        ct, cb = bm.verts.new(S0 + Nn * 0.0018), bm.verts.new(S0 - Nn * 0.0012)
        r1t = [bm.verts.new(s + Nn * 0.0018) for s in S1]; r2t = [bm.verts.new(s + Nn * 0.0018) for s in S2]
        r1b = [bm.verts.new(s - Nn * 0.0012) for s in S1]; r2b = [bm.verts.new(s - Nn * 0.0012) for s in S2]
        flange = []
        for k in range(n):
            k1 = (k + 1) % n
            flange += [bm.faces.new((ct, r1t[k], r1t[k1])), bm.faces.new((r1t[k], r2t[k], r2t[k1], r1t[k1])),
                       bm.faces.new((cb, r1b[k1], r1b[k])), bm.faces.new((r1b[k], r1b[k1], r2b[k1], r2b[k])),
                       bm.faces.new((r2b[k], r2b[k1], r2t[k1], r2t[k]))]
        R['flange_max_lift_mm' + sfx] = round(max((s - P).dot(Nn) for s in S2) * 1000, 2); R['flange_min_lift_mm' + sfx] = round(min((s - P).dot(Nn) for s in S2) * 1000, 2)
        d = (Nn * math.cos(math.radians(T_LEAN)) + t2 * math.sin(math.radians(T_LEAN))).normalized()
        e2 = (t2 - d * t2.dot(d)).normalized(); e1 = d.cross(e2).normalized()
        base = W(0, 0, 0.0); m = 16; Lm, La = 0.5 * (T_LF + T_LA), 0.5 * (T_LF - T_LA)
        dirs = [e1 * math.cos(2 * math.pi * k / m) + e2 * math.sin(2 * math.pi * k / m) for k in range(m)]
        Lk = [Lm - La * math.sin(2 * math.pi * k / m) for k in range(m)]
        ob_ = [bm.verts.new(base + dirs[k] * T_RO) for k in range(m)]
        oe = [bm.verts.new(base + dirs[k] * T_RO + d * Lk[k]) for k in range(m)]
        ie = [bm.verts.new(base + dirs[k] * T_RI + d * Lk[k]) for k in range(m)]
        ib = [bm.verts.new(base + dirs[k] * T_RI + d * (Lk[k] - T_BORE)) for k in range(m)]
        tube = []
        for k in range(m):
            k1 = (k + 1) % m
            tube.append(bm.faces.new((ob_[k], ob_[k1], oe[k1], oe[k])))          # outer wall
            tube.append(bm.faces.new((oe[k], oe[k1], ie[k1], ie[k])))            # scarf-cut end ring
            tube.append(bm.faces.new((ie[k], ie[k1], ib[k1], ib[k])))            # bore wall
        tube.append(bm.faces.new(list(reversed(ib))))                            # bore bottom
        tube.append(bm.faces.new(list(ob_)))                                     # root cap (inside the flange)
        allf = flange + tube
        bmesh.ops.recalc_face_normals(bm, faces=allf)
        for f in allf:
            f.smooth = False
            for l in f.loops: l[uvl].uv = DARK
        for f in tube[0:3 * m:3]: f.smooth = True                               # outer wall smooth, everything else flat
        for e in bm.edges: e.smooth = all(f.smooth for f in e.link_faces)
        me = bpy.data.meshes.new('PYL_DrainMast' + sfx + '_v199'); bm.normal_update(); bm.to_mesh(me); bm.free(); pbm.free()
        old = ob.data
        for mt in old.materials: me.materials.append(mt)
        me.polygons.foreach_set('material_index', [0] * len(me.polygons)); me.update()
        ob.data = me
        if old.users == 0: bpy.data.meshes.remove(old)
        me.name = 'PYL_DrainMast' + sfx
        ob['tag'] = 'v199'; ob['detail'] = ('Pylon drain TUBE (v1.99, the author 2026-11-19 "That\'s actually a tube"): dark flange 66 mm (conforming), tube 22 mm OD leaning 10 deg aft, '
                                            'scarf end 50 / 30 mm (opening aft-down), bore 15 mm; keel STA 10.68 (cabin cameras put it on the photo tube).')
        R['tube' + sfx] = {'P': [round(c, 4) for c in P], 'n': [round(c, 3) for c in Nn], 'verts': len(me.vertices), 'faces': len(me.polygons)}
    # ------------------------------------------------------------------ 2. nacelle drain BLADE (NAC_DoorRDetails)
    dL, dR = bpy.data.objects['NAC_DoorRDetails_L'], bpy.data.objects['NAC_DoorRDetails_R']
    R['doorR_details_shared_mesh'] = dL.data == dR.data
    M = dL.matrix_world.copy(); Minv = M.inverted()                                     # world (frame 0, doors closed) -> the details' local space
    R['doorR_details_L_mw_dev'] = max(abs(M[i][j] - (1.0 if i == j else 0.0)) for i in range(4) for j in range(4))
    if R['doorR_details_L_mw_dev'] > 0.01: R['problems'].append('NAC_DoorRDetails_L far from identity at frame 0: %.4f' % R['doorR_details_L_mw_dev'])
    dbm, dbv, duv = world_bvh(bpy.data.objects['NAC_CowlDoorR_L'], dg)
    def skin(x, y):
        hit = dbv.ray_cast(Vector((x, y, 1.5)), Vector((0, 0, 1)))
        if hit[0] is None: raise RuntimeError('no door skin at %.3f %.3f' % (x, y))
        return hit
    xb, le, ch, Lb, rk, emb = BL['x'], BL['le'], BL['chord'], BL['len'], math.radians(BL['rake']), BL['embed']; tr = BL['thick'] / ch
    h0 = skin(xb, le + 0.5 * ch); z0 = h0[0].z; skin_uv = uv_at(dbm, duv, h0[2], h0[0])
    xs = [0.5 * (1 - math.cos(math.pi * i / 10)) for i in range(11)]
    sec = [(x, naca(x, tr)) for x in xs] + [(x, -naca(x, tr)) for x in xs[9:0:-1]]          # 20 points, LE -> upper -> TE -> lower
    root_pts, tip_pts = [], []
    for xc, hw in sec:
        y = le + xc * ch; xl = xb + hw * ch
        root_pts.append(Vector((xl, y, skin(xl, y)[0].z + emb)))
        tip_pts.append(Vector((xl, y + math.tan(rk) * Lb, z0 - Lb)))
    def edit_doordetails(me, tag):
        bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); uvl = bm.loops.layers.uv['UV_TEX']
        seen = set(); rm = []; nisl = 0
        for v in bm.verts:
            if v.index in seen or (M @ v.co).z > 2.20: continue
            st = [v]; comp = []; seen.add(v.index)
            while st:
                x = st.pop(); comp.append(x)
                for e in x.link_edges:
                    u = e.other_vert(x)
                    if u.index not in seen: seen.add(u.index); st.append(u)
            rm += comp; nisl += 1
        nrm = len(rm); bmesh.ops.delete(bm, geom=rm, context='VERTS')
        slots = [s.name if s else None for s in me.materials]
        i_paint, i_dark = slots.index('M_NacPaint'), slots.index('M_Dark')
        r = [bm.verts.new(Minv @ p) for p in root_pts]; t = [bm.verts.new(Minv @ p) for p in tip_pts]; k = len(r); nf = []
        for i in range(k): nf.append(bm.faces.new((r[i], r[(i + 1) % k], t[(i + 1) % k], t[i])))
        cap_t = bm.faces.new(list(t)); cap_r = bm.faces.new(list(reversed(r)))
        bmesh.ops.recalc_face_normals(bm, faces=nf + [cap_t, cap_r])
        for f in nf: f.material_index = i_paint; f.smooth = True
        cap_r.material_index = i_paint; cap_r.smooth = False; cap_t.material_index = i_dark; cap_t.smooth = False
        for f in nf + [cap_r]:
            for l in f.loops: l[uvl].uv = skin_uv
        for l in cap_t.loops: l[uvl].uv = DARK
        te = 10                                                                         # TE point index in the ring
        for e in bm.edges:
            vs = set(e.verts)
            if vs <= set(r) or vs <= set(t) or vs == {r[te], t[te]}: e.smooth = False
        bm.normal_update(); bm.to_mesh(me); bm.free(); me.update()
        return {'islands_removed': nisl, 'verts_removed': nrm, 'faces_added': len(nf) + 2, 'slots': slots}
    R['blade'] = {'root_mid_skin': [round(c, 4) for c in h0[0]], 'skin_uv': [round(c, 5) for c in skin_uv], 'tip_z': round(z0 - Lb, 4),
                  'root_LE': [round(c, 4) for c in root_pts[0]], 'root_TE': [round(c, 4) for c in root_pts[10]], 'tip_LE': [round(c, 4) for c in tip_pts[0]],
                  'tip_TE': [round(c, 4) for c in tip_pts[10]]}
    if R['doorR_details_shared_mesh']:
        R['blade']['edit'] = edit_doordetails(dL.data, 'shared')
    else:
        cL = np.zeros(len(dL.data.vertices) * 3); dL.data.vertices.foreach_get('co', cL)
        cR = np.zeros(len(dR.data.vertices) * 3); dR.data.vertices.foreach_get('co', cR)
        if len(cL) != len(cR) or np.abs(cL - cR).max() > 1e-5: raise RuntimeError('NAC_DoorRDetails L / R meshes differ in local coords')
        R['blade']['edit_L'] = edit_doordetails(dL.data, 'L'); R['blade']['edit_R'] = edit_doordetails(dR.data, 'R')
    for o in (dL, dR): o['v199'] = 'drain blade rebuilt (the author 2026-11-19 photos)'
    dbm.free()
    # ------------------------------------------------------------------ 3. outboard pylon vent + ground symbol (new objects)
    col = {1: bpy.data.collections['EXT_Engine_L'], -1: bpy.data.collections['EXT_Engine_R']}
    for sd, sfx in ((1, '_L'), (-1, '_R')):
        de = bpy.data.objects['PYL_Details' + sfx]; py = bpy.data.objects['PYL_Pylon' + sfx]
        if de.matrix_world != de.matrix_world.Identity(4) or py.matrix_world != py.matrix_world.Identity(4): raise RuntimeError('non-identity pylon ' + sfx)
        pb = bmesh.new(); pb.from_mesh(py.data); pb.faces.ensure_lookup_table(); tree = BVHTree.FromBMesh(pb); puv = pb.loops.layers.uv['UV_TEX']
        nout = float(sd); xface = sd * 3.711
        def surf(y, z):
            loc, nrm, fi, dist = tree.ray_cast(Vector((xface + nout * 0.6, y, z)), Vector((-nout, 0, 0)))
            if loc is None: raise RuntimeError('no pylon skin at %.3f %.3f' % (y, z))
            return loc, nrm, fi
        src = bmesh.new(); src.from_mesh(de.data); src.faces.ensure_lookup_table(); suv = src.loops.layers.uv['UV_TEX']
        seen = set(); isl = []
        for f in src.faces:
            if f.index in seen: continue
            st = [f]; comp = []; seen.add(f.index)
            while st:
                x = st.pop(); comp.append(x)
                for v in x.verts:
                    for g in v.link_faces:
                        if g.index not in seen: seen.add(g.index); st.append(g)
            isl.append(comp)
        def info(c):
            vs = {v for f in c for v in f.verts}
            return {'faces': c, 'n': len(vs), 'mat': c[0].material_index, 'xc': sum(v.co.x for v in vs) / len(vs), 'yc': sum(v.co.y for v in vs) / len(vs),
                    'zc': sum(v.co.z for v in vs) / len(vs), 'y0': min(v.co.y for v in vs), 'y1': max(v.co.y for v in vs)}
        I = [info(c) for c in isl]
        outF = [d for d in I if (d['xc'] - sd * 3.556) * nout > 0 and d['y0'] > 8.40 and d['y1'] < 8.90]
        vent = [d for d in outF if not (d['mat'] == 0 and d['n'] == 162) and not (d['mat'] == 1 and d['n'] == 16)]
        if len(vent) != 3: raise RuntimeError('outboard vent parts %s: %d' % (sfx, len(vent)))
        vy = sum(d['yc'] for d in vent) / 3; vz = sum(d['zc'] for d in vent) / 3; dy, dz = VENT[0] - vy, VENT[1] - vz
        bm = bmesh.new(); nuv = bm.loops.layers.uv.new('UV_TEX'); vm = {}; mi = []; nproj = 0
        for d in vent:
            for f in d['faces']:
                for v in f.verts:
                    if v not in vm:
                        off = (v.co.x - surf(v.co.y, v.co.z)[0].x) * nout
                        loc = surf(v.co.y + dy, v.co.z + dz)[0]
                        vm[v] = bm.verts.new(Vector((loc.x + off * nout, v.co.y + dy, v.co.z + dz)))
            for f in d['faces']:
                nf = bm.faces.new([vm[v] for v in f.verts]); nf.material_index = f.material_index; nf.smooth = f.smooth; mi.append(f.material_index)
                for l0, l1 in zip(f.loops, nf.loops):
                    if f.material_index == 0:
                        loc, nrm, fi = surf(l1.vert.co.y, l1.vert.co.z); l1[nuv].uv = uv_at(pb, puv, fi, loc); nproj += 1
                    else: l1[nuv].uv = l0[suv].uv.copy()
            for f in d['faces']:
                for e in f.edges:
                    ne = bm.edges.get((vm[e.verts[0]], vm[e.verts[1]]))
                    if ne is not None: ne.smooth = e.smooth
        dk = [d for d in vent if d['mat'] == 2]
        VDARK = tuple(dk[0]['faces'][0].loops[0][suv].uv) if dk else DARK
        # ground symbol: stem on top, three bars below, 0.6 mm proud, dark
        loc, nrm, fi = surf(*SYM); N = nrm.normalized()
        if N.x * nout < 0: N = -N
        up = Vector((0, 0, 1)); up = (up - N * up.dot(N)).normalized(); fwd = Vector((0, -1, 0)); fwd = (fwd - N * fwd.dot(N)).normalized()
        def rect(u0, u1, v0, v1):
            pts = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
            lo = [bm.verts.new(loc + fwd * u + up * v - N * 0.0006) for u, v in pts]; hi = [bm.verts.new(loc + fwd * u + up * v + N * 0.0006) for u, v in pts]
            fs = [bm.faces.new(hi)] + [bm.faces.new((lo[k], lo[(k + 1) % 4], hi[(k + 1) % 4], hi[k])) for k in range(4)] + [bm.faces.new(list(reversed(lo)))]
            bmesh.ops.recalc_face_normals(bm, faces=fs)
            for f in fs:
                f.material_index = 2; f.smooth = False; mi.append(2)
                for l in f.loops: l[nuv].uv = VDARK
        rect(-0.0013, 0.0013, 0.0010, 0.0130)                                       # stem
        for vc, w in ((-0.0003, 0.020), (-0.0051, 0.013), (-0.0099, 0.006)): rect(-w / 2, w / 2, vc - 0.0013, vc + 0.0013)
        me = bpy.data.meshes.new('PYL_OutbdMarks' + sfx); mi2 = [f.material_index for f in bm.faces]; bm.normal_update(); bm.to_mesh(me); bm.free(); src.free(); pb.free()
        for mt in de.data.materials: me.materials.append(mt)
        me.polygons.foreach_set('material_index', mi2); me.update()
        ob = bpy.data.objects.new('PYL_OutbdMarks' + sfx, me); col[sd].objects.link(ob)
        ob['tag'] = 'v199'; ob['detail'] = ('Outboard pylon face: stand-alone flush vent (copy of the forward-oval vent) at STA 9.48 / WL 3.59 and the ground '
                                            '(earth) symbol at STA 9.69 / WL 3.55 - ground photos ce / taos via homographies, ESTIMATED +-0.1 m.')
        got = [p.material_index for p in me.polygons]
        if got != mi2: R['problems'].append('material indices lost ' + sfx)
        R['marks' + sfx] = {'vent_from': [round(vy, 4), round(vz, 4)], 'vent_to': VENT, 'symbol': [round(c, 4) for c in loc], 'n': [round(c, 3) for c in N],
                            'faces': len(me.polygons), 'slots': {str(k): got.count(k) for k in sorted(set(got))}, 'lip_loops_projected': nproj}
    after = {o.name: fp(o) for o in bpy.data.objects if o.type == 'MESH'}
    exp_changed = {'NAC_DoorRDetails_L', 'NAC_DoorRDetails_R', 'PYL_DrainMast_L', 'PYL_DrainMast_R'}
    changed = sorted(n for n in before if before[n] != after.get(n)); new = sorted(n for n in after if n not in before)
    R['objects_changed'] = changed; R['objects_new'] = new
    if set(changed) - exp_changed: R['problems'].append('unexpected objects changed: %s' % sorted(set(changed) - exp_changed))
    if set(new) != {'PYL_OutbdMarks_L', 'PYL_OutbdMarks_R'}: R['problems'].append('unexpected new objects: %s' % new)
    bpy.ops.wm.save_as_mainfile(filepath=OUT, copy=True, compress=True, relative_remap=False)
    R['out_md5'] = md5(OUT); R['ok'] = not R['problems']
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-3000:]
json.dump(R, open(REP, 'w'), indent=1, default=str); print('V199_BUILD', R.get('ok'))
