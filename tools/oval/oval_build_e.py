# Pylon oval inspection panels r1 (the author 2026-11-19: "yes you can rebuild them to make as accurate as possible").
# Rebuilds PYL_Details_L / _R (ext5_freeze R2 - changed on the author's request) from their own parts:
#   inboard faces : FWD panel with the NACA vent at STA 8.647 / WL 3.641 and AFT plain panel at STA 9.554 / WL 3.597
#   outboard faces: FWD panel with the vent only (ground photos of the outboard side show one vented oval, none aft; position = the
#                   inboard one, INFERRED)
#   size 0.285 x 0.152 m (both), major axis rising 3 deg forward (parallel to the S1 seam), 24 fasteners on a ring 12 mm inside the edge,
#   vent aft end 5.5 mm aft of the panel centre.  Measured on IMG_9509 / IMG_9513 with whole-frame cameras (nacelle exit / joint ring /
#   louvres + the nacelle's lower silhouette across the frame; 6 solves, spread +-3 cm) - the old camera folded over forward of STA ~8.9.
# Parts are the existing ones transformed: plate = the old plate scaled / rotated / moved (same topology; e: UVs = the pylon skin's UVs
# under it, so every livery paints the plate like the skin it covers - the old plate islands carry the old position's paint / AO), fasteners = copies
# of the old fasteners (UVs of fastener k mod 18), vent = the old vent moved; every vertex keeps its old offset from the pylon skin
# (ray cast onto PYL_Pylon_<side> along the face normal).  Nothing else changes (fingerprint check over all other mesh objects).
#   blender -b <main.blend> --python oval_build.py -- <out.blend> <report.json>
import bpy, bmesh, sys, json, math, hashlib, traceback
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import barycentric_transform
a = sys.argv[sys.argv.index('--') + 1:]; OUT, REP = a[0], a[1]
R = {'base': bpy.data.filepath, 'ok': False, 'problems': [], 'objects': {}}
PAN_F = (8.647, 3.641); PAN_A = (9.554, 3.597); A1, B1 = 0.285 / 2, 0.152 / 2; TILT = math.radians(3.0)
NF = 24; INSET = 0.012; VENT_AFT = 0.0055
def mesh_fp(o):
    me = o.data; h = hashlib.md5()
    co = [0.0] * (len(me.vertices) * 3); me.vertices.foreach_get('co', co); h.update(str([round(c, 6) for c in co]).encode())
    h.update(str([tuple(p.vertices) for p in me.polygons]).encode()); h.update(str([tuple(round(x, 6) for x in r) for r in o.matrix_world]).encode())
    h.update(str([s.material.name if s.material else None for s in o.material_slots]).encode())
    return h.hexdigest()
try:
    fp0 = {o.name: mesh_fp(o) for o in bpy.data.objects if o.type == 'MESH'}
    for sfx, sg in (('_L', 1.0), ('_R', -1.0)):
        de = bpy.data.objects['PYL_Details' + sfx]; py = bpy.data.objects['PYL_Pylon' + sfx]
        if de.matrix_world != de.matrix_world.Identity(4) or py.matrix_world != py.matrix_world.Identity(4): raise RuntimeError('non-identity matrix ' + sfx)
        pb = bmesh.new(); pb.from_mesh(py.data); tree = BVHTree.FromBMesh(pb)
        def surf(y, z, nout, xface):
            o = Vector((xface + nout * 0.6, y, z)); d = Vector((-nout, 0, 0)); loc, nrm, fi, dist = tree.ray_cast(o, d)
            if loc is None: raise RuntimeError('no pylon skin at %.3f %.3f' % (y, z))
            return loc.x
        pb.faces.ensure_lookup_table(); puv = pb.loops.layers.uv[de.data.uv_layers[0].name]
        def skin_uv(y, z, nout, xface):
            # e: the pylon skin's own UV at (y, z) on this side face, so a plate shows exactly the paint (any livery) of the skin it covers
            o = Vector((xface + nout * 0.6, y, z)); d = Vector((-nout, 0, 0)); loc, nrm, fi, dist = tree.ray_cast(o, d)
            if loc is None: raise RuntimeError('no pylon skin UV at %.3f %.3f' % (y, z))
            L = pb.faces[fi].loops; P = [l.vert.co for l in L]; U = [l[puv].uv.to_3d() for l in L]
            best = None
            for k in range(1, len(L) - 1):
                b = barycentric_transform(loc, P[0], P[k], P[k + 1], U[0], U[k], U[k + 1])
                w = barycentric_transform(loc, P[0], P[k], P[k + 1], Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1)))
                inside = min(w) > -1e-4
                if inside or best is None: best = (b.x, b.y)
                if inside: break
            return best, fi
        src = bmesh.new(); src.from_mesh(de.data); src.verts.ensure_lookup_table(); src.faces.ensure_lookup_table()
        uvl = src.loops.layers.uv[0]
        # islands (face sets)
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
            vs = {v for f in c for v in f.verts}; ys = [v.co.y for v in vs]; zs = [v.co.z for v in vs]; xs = [v.co.x for v in vs]
            return {'faces': c, 'verts': vs, 'n': len(vs), 'mat': c[0].material_index, 'y0': min(ys), 'y1': max(ys), 'z0': min(zs), 'z1': max(zs),
                    'xc': sum(xs) / len(xs), 'yc': sum(ys) / len(ys), 'zc': sum(zs) / len(zs)}
        I = [info(c) for c in isl]
        xmid = sg * 3.556
        newbm = bmesh.new(); nuv = newbm.loops.layers.uv.new(de.data.uv_layers[0].name)
        rep = {'islands_in': len(I)}
        for face in ('in', 'out'):
            nout = (-1.0 if face == 'in' else 1.0) * sg                     # outward normal x of this side face
            on = [d for d in I if (d['xc'] - xmid) * nout > 0]
            xface = min(d['xc'] for d in on) if nout < 0 else max(d['xc'] for d in on)
            def bucket(lo, hi): return [d for d in on if d['y0'] > lo and d['y1'] < hi]
            p855 = bucket(8.40, 8.70); p968 = bucket(9.53, 9.83)
            plate_F = [d for d in p855 if d['mat'] == 0 and d['n'] == 162]; plate_A = [d for d in p968 if d['mat'] == 0 and d['n'] == 162]
            fast = [d for d in p855 if d['mat'] == 1 and d['n'] == 16]
            vent = [d for d in p855 if not (d['mat'] == 0 and d['n'] == 162) and not (d['mat'] == 1 and d['n'] == 16)]
            if len(plate_F) != 1 or len(plate_A) != 1 or len(fast) != 18 or len(vent) != 3:
                raise RuntimeError('template parts %s %s: plates %d/%d fasteners %d vent %d' % (sfx, face, len(plate_F), len(plate_A), len(fast), len(vent)))
            fast.sort(key=lambda d: math.atan2(d['zc'] - 3.61, d['yc'] - 8.55))
            def emit(faces, xf, proj=False):
                """copy faces into newbm with vertex transform xf(v) -> Vector, keeping material / smooth / UVs (proj: UVs = the pylon
                skin's UVs under each new vertex instead of the old island's)"""
                vm = {}
                for f in faces:
                    for v in f.verts:
                        if v not in vm: vm[v] = newbm.verts.new(xf(v))
                for f in faces:
                    try: nf = newbm.faces.new([vm[v] for v in f.verts])
                    except ValueError: R['problems'].append('dup face'); continue
                    nf.material_index = f.material_index; nf.smooth = f.smooth
                    for l0, l1 in zip(f.loops, nf.loops):
                        if proj:
                            uv, fi = skin_uv(l1.vert.co.y, l1.vert.co.z, nout, xface); l1[nuv].uv = uv; PF.add(fi)
                        else: l1[nuv].uv = l0[uvl].uv.copy()
                for f in faces:                                               # edge sharpness (the 'sharp_edge' attribute)
                    for e in f.edges:
                        ne = newbm.edges.get((vm[e.verts[0]], vm[e.verts[1]]))
                        if ne is not None: ne.smooth = e.smooth
            def place(c, ylz, s, t):
                ca, sa = math.cos(TILT), math.sin(TILT)
                return c[0] + s * ca + t * sa, c[1] - s * sa + t * ca
            def resurf(v, y, z):
                off = (v.co.x - surf(v.co.y, v.co.z, nout, xface)) * nout          # old offset along the outward normal
                return Vector((surf(y, z, nout, xface) + off * nout, y, z))
            panels = [('F', PAN_F, plate_F[0])] + ([('A', PAN_A, plate_A[0])] if face == 'in' else [])
            for tag, c, pl in panels:
                yc0, zc0 = 0.5 * (pl['y0'] + pl['y1']), 0.5 * (pl['z0'] + pl['z1']); a0, b0 = 0.5 * (pl['y1'] - pl['y0']), 0.5 * (pl['z1'] - pl['z0'])
                def xf_plate(v, yc0=yc0, zc0=zc0, a0=a0, b0=b0, c=c):
                    y, z = place(c, None, (v.co.y - yc0) / a0 * A1, (v.co.z - zc0) / b0 * B1); return resurf(v, y, z)
                PF = set(); emit(pl['faces'], xf_plate, proj=True)
                rep['%s_%s_skin_faces' % (face, tag)] = len(PF)
                for k in range(NF):
                    # equal arc length on the inset ellipse
                    aa, bb = A1 - INSET, B1 - INSET
                    ts = [2 * math.pi * i / 2000 for i in range(2001)]; P = [(aa * math.cos(t), bb * math.sin(t)) for t in ts]
                    L = [0.0]
                    for i in range(1, len(P)): L.append(L[-1] + math.hypot(P[i][0] - P[i - 1][0], P[i][1] - P[i - 1][1]))
                    tgt = L[-1] * (k + 0.5) / NF; j = min(range(len(L)), key=lambda i: abs(L[i] - tgt)); s, t = P[j]
                    fy, fz = place(c, None, s, t); tf = fast[k % 18]
                    def xf_f(v, tf=tf, fy=fy, fz=fz):
                        y = fy + (v.co.y - tf['yc']); z = fz + (v.co.z - tf['zc']); return resurf(v, y, z)
                    emit(tf['faces'], xf_f)
                if tag == 'F':
                    vy1 = max(d['y1'] for d in vent if d['mat'] == 2 and d['n'] == 90)        # old slot's aft end
                    dys = 0.0; vzc = sum(d['zc'] for d in vent) / 3
                    for d in vent:
                        def xf_v(v, c=c, vy1=vy1, vzc=vzc):
                            s = (v.co.y - vy1) + VENT_AFT; t = v.co.z - vzc; y, z = place(c, None, s, t); return resurf(v, y, z)
                        emit(d['faces'], xf_v, proj=(d['mat'] == 0))          # the painted vent lip takes the skin paint too
                rep['%s_%s' % (face, tag)] = {'centre': c, 'template_centre': [round(yc0, 4), round(zc0, 4)], 'template_size': [round(2 * a0, 4), round(2 * b0, 4)]}
        newbm.verts.ensure_lookup_table(); newbm.faces.ensure_lookup_table()
        dmax = 0.0
        for v in newbm.verts:                                        # every new vertex within 12 mm of the pylon skin
            nout = 1.0 if (v.co.x - xmid) > 0 else -1.0
            dmax = max(dmax, abs(v.co.x - surf(v.co.y, v.co.z, nout, xmid + nout * 0.16)))
        rep['max_skin_offset_mm'] = round(dmax * 1000, 2)
        rats = []                                                      # UV seam check on the skin-projected (slot 0) faces
        for f in newbm.faces:
            if f.material_index != 0: continue
            for l in f.loops:
                l2 = l.link_loop_next; d3 = (l.vert.co - l2.vert.co).length
                if d3 > 0.004: rats.append((l[nuv].uv - l2[nuv].uv).length / d3)
        rats.sort(); med = rats[len(rats) // 2]; rep['uv_per_m_median'] = round(med, 4); rep['uv_per_m_max_ratio'] = round(rats[-1] / med, 2)
        if rats[-1] > 3 * med: R['problems'].append('plate UVs cross a skin UV seam %s (ratio %.1f)' % (sfx, rats[-1] / med))
        if dmax > 0.012: R['problems'].append('part off the skin %s %.1f mm' % (sfx, dmax * 1000))
        rep['sharp_edges_old'] = sum(1 for e in de.data.edges if e.use_edge_sharp); rep['sharp_edges_new'] = sum(1 for e in newbm.edges if not e.smooth)
        rep['old_custom_normals'] = bool(de.data.has_custom_normals); rep['old_attrs'] = sorted(a.name for a in de.data.attributes)
        # check: every new vertex sits within 10 mm of the pylon skin, plates within the side face
        me_new = bpy.data.meshes.new('PYL_Details' + sfx + '_v198')
        mi = [f.material_index for f in newbm.faces]
        newbm.to_mesh(me_new); newbm.free(); src.free(); pb.free()
        old = de.data
        for m in old.materials: me_new.materials.append(m)            # (materials.clear() would reset every face to slot 0)
        me_new.polygons.foreach_set('material_index', mi); me_new.update()
        de.data = me_new
        got = [p.material_index for p in me_new.polygons]
        rep['faces_per_slot'] = {str(k): got.count(k) for k in sorted(set(got))}
        if got != mi: R['problems'].append('material indices lost ' + sfx)
        if old.users == 0: bpy.data.meshes.remove(old)
        me_new.name = 'PYL_Details' + sfx
        de['ext5_rebuilt'] = 'v198 ovals r1 (the author 2026-11-19)'
        # report: islands / bbox per face
        bm2 = bmesh.new(); bm2.from_mesh(me_new)
        rep.update({'verts': len(me_new.vertices), 'faces': len(me_new.polygons), 'mats': [m.name for m in me_new.materials]})
        bm2.free()
        R['objects']['PYL_Details' + sfx] = rep
    fp1 = {o.name: mesh_fp(o) for o in bpy.data.objects if o.type == 'MESH'}
    R['objects_changed'] = sorted(n for n in fp0 if n not in ('PYL_Details_L', 'PYL_Details_R') and fp1.get(n) != fp0[n])
    R['objects_added'] = sorted(set(fp1) - set(fp0)); R['objects_removed'] = sorted(set(fp0) - set(fp1))
    if R['objects_changed'] or R['objects_added'] or R['objects_removed']: R['problems'].append('other objects changed')
    bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True, relative_remap=False, copy=True)
    R['ok'] = not R['problems']
except Exception as e:
    R['err'] = traceback.format_exc()
json.dump(R, open(REP, 'w'), indent=1, default=str)
