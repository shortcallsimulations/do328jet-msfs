"""DO328JET ext3 r1d (2026-10-29): E2 door seal gaps (claude/exterior_audit_p1_20261029.md).
Every door / hatch sits in its cut-out with a ~5 mm gap (main door, service, Type III; baggage fwd ~15 mm) through a 20 mm skin, and
nothing is behind the gap, so at some angles the cabin liner / floor / baggage lining shows through as a light line (audit: main door
fwd edge + sill 2.95 k px, service 2.7 k, baggage 2.5 k, Type III L lower edge).
Fix: one new static object FUS_DoorSeals (collection of FUS_Fuselage, material M_DoorSeal = copy of M_Dark): for each door a dark band
just behind the skin, following the door outline: 3 mm deeper than the thicker of door / fuselage skin (measured along the cut-wall
direction per outline vertex), from L_in under the door edge to 10 mm past the fuselage cut edge, facing out.  Looking into the gap you
now see dark seal.  Outward-opening doors L_in = 6 mm (when open: a 6 mm dark lip inside the opening = the seal), hatches that move
inward (Type III, roof) L_in = 2 mm (their edge passes the band).  Door meshes are unchanged; everything at frame 0.
The object is flagged 'single_sided' (exporter culls its back): from the cabin side the bands are never drawn.
Usage: blender -b <in.blend> --factory-startup --python fix_seals.py -- <check|save> [out.blend] <report.json>
"""
import bpy, bmesh, sys, json, math, hashlib
from mathutils import Vector
from mathutils.bvhtree import BVHTree
argv = sys.argv[sys.argv.index('--') + 1:]
MODE = argv[0]; OUT = argv[1] if MODE == 'save' else None; REP = argv[-1]
NOINT = 'noint' in argv          # r1e: skip part 2 (interior CAB_PartitionFwd) for an exterior-only build
sc = bpy.context.scene; sc.frame_set(0); dg = bpy.context.evaluated_depsgraph_get()
DOORS = {'DOOR_Main_L': 0.006, 'DOOR_Service_R': 0.006, 'DOOR_Baggage_L': 0.006, 'HATCH_TypeIII_L': 0.002, 'HATCH_TypeIII_R': 0.002, 'HATCH_Roof': 0.002}
ZC, PAST, BEHIND = 2.5, 0.010, 0.003
R = {'mode': MODE, 'doors': {}}
def rhat(p): return Vector((p.x, 0.0, p.z - ZC)).normalized()
def wbm(o):
    oe = o.evaluated_get(dg); m = oe.to_mesh(); bm = bmesh.new(); bm.from_mesh(m); oe.to_mesh_clear(); bm.transform(o.matrix_world)
    bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table(); bm.edges.ensure_lookup_table(); bm.normal_update(); return bm
def bbox(o):
    b = [o.matrix_world @ Vector(c) for c in o.bound_box]; return [min(p[i] for p in b) for i in range(3)], [max(p[i] for p in b) for i in range(3)]
def med(a, k=3):
    n = len(a); return [sorted(a[(i + j) % n] for j in range(-k, k + 1))[k] for i in range(n)]
FUSO = [o for o in sc.objects if o.type == 'MESH' and o.name.startswith('FUS_') and o.name != 'FUS_DoorSeals' and not o.hide_render]
allV = []; allF = []; allUV = []; per = {}
for dn, LIN in DOORS.items():
    d = bpy.data.objects[dn]; bm = wbm(d); T_d = BVHTree.FromBMesh(bm)
    lo, hi = bbox(d); lo = [x - 0.06 for x in lo]; hi = [x + 0.06 for x in hi]
    fv = []; ff = []; fn = []
    for o in FUSO:
        bl, bh = bbox(o)
        if any(bh[i] < lo[i] or bl[i] > hi[i] for i in range(3)): continue
        fb = wbm(o); off = len(fv)
        fv += [v.co.copy() for v in fb.verts]; ff += [tuple(off + v.index for v in f.verts) for f in fb.faces]; fn.append(o.name); fb.free()
    T_f = BVHTree.FromPolygons(fv, ff)
    # outer faces: facing out and the first thing hit from outside
    outer = set()
    for f in bm.faces:
        c = f.calc_center_median(); r = rhat(c)
        if f.normal.dot(r) < 0.85: continue          # r1a 0.5 took the main door's sill face (n.r 0.64) as outer skin
        loc, nrm, idx, dist = T_d.ray_cast(c + r * 0.2, -r, 0.25)
        if idx == f.index or (loc is not None and (loc - c).length < 5e-4): outer.add(f.index)
    oe = [e for e in bm.edges if sum(1 for f in e.link_faces if f.index in outer) == 1]
    # chain into loops, keep the longest (= the perimeter)
    adj = {}
    for e in oe:
        a, b = e.verts; adj.setdefault(a.index, []).append((b.index, e)); adj.setdefault(b.index, []).append((a.index, e))
    used = set(); loops = []
    for e0 in oe:
        if e0.index in used: continue
        a, b = e0.verts[0].index, e0.verts[1].index; chain = [a, b]; ech = [e0]; used.add(e0.index); closed = False
        while True:
            nx = [(w, e) for w, e in adj.get(chain[-1], []) if e.index not in used]
            if not nx: break
            w, e = nx[0]; used.add(e.index); ech.append(e)
            if w == chain[0]: closed = True; break
            chain.append(w)
        L = sum(e.calc_length() for e in ech); loops.append((L, chain, ech, closed))
    loops.sort(key=lambda x: -x[0]); L, chain, ech, closed = loops[0]
    C = sum((bm.faces[i].calc_center_median() for i in outer), Vector()) / max(1, len(outer))
    n = len(chain); P = [bm.verts[i].co.copy() for i in chain]
    # wall normal per loop edge = the non-outer face on it
    wn = []
    for k, e in enumerate(ech[:n]):
        wf = [f for f in e.link_faces if f.index not in outer]
        wn.append(wf[0].normal.copy() if wf else None)
    rows = []; miss = {'T': 0, 'g': 0, 'Tf': 0}
    # which side of the loop is outside the door: (t x r) points away from the door for most vertices, or towards it
    sg = 1.0 if sum(((P[(i + 1) % n] - P[i - 1]).normalized().cross(rhat(P[i]))).dot(P[i] - C) for i in range(n)) > 0 else -1.0
    nwall = 0
    for i in range(n):
        p = P[i]; t = (P[(i + 1) % n] - P[i - 1]).normalized()
        nw0 = (t.cross(rhat(p)) * sg).normalized()
        cand = [w for w in (wn[i - 1], wn[i % len(wn)]) if w is not None and abs(w.dot(nw0)) > 0.5]
        nw = sum(((w if w.dot(nw0) > 0 else -w) for w in cand), Vector()) if cand else nw0.copy()
        nw = (nw - t * nw.dot(t)).normalized(); nwall += 1 if cand else 0
        dd = nw.cross(t).normalized()
        if dd.dot(rhat(p)) > 0: dd = -dd
        loc, nrm, idx, dist = T_d.ray_cast(p + dd * 0.001 - nw * 0.003, dd, 0.08)
        T = dist + 0.001 if loc is not None else None
        g0 = p + dd * 0.002 + nw * 0.0005
        loc, nrm, idx, dist = T_f.ray_cast(g0, nw, 0.03)
        g = dist + 0.0005 if loc is not None else None
        Tf = None
        if loc is not None:
            l2, n2, i2, d2 = T_f.ray_cast(loc + nw * 0.003, dd, 0.08)
            Tf = d2 + 0.002 if l2 is not None else None
        rows.append([p, t, nw, dd, T, g, Tf])
    for k, key in ((4, 'T'), (5, 'g'), (6, 'Tf')):
        vals = [r[k] for r in rows if r[k] is not None]; dflt = sorted(vals)[len(vals) // 2] if vals else 0.02
        miss[key] = sum(1 for r in rows if r[k] is None)
        for r in rows:
            if r[k] is None: r[k] = dflt
    Ds = med([max(r[4], r[6]) + BEHIND for r in rows]); Gs = med([min(r[5], 0.025) for r in rows])
    # r1d: smooth the frames over +-2 vertices (r1c twisted at 2 corners), then ONE winding for the whole band
    NW = []; DD = []
    for i in range(n):
        t = rows[i][1]
        nw = sum((rows[(i + k) % n][2] for k in range(-2, 3)), Vector()); nw = (nw - t * nw.dot(t)).normalized()
        dd = sum((rows[(i + k) % n][3] for k in range(-2, 3)), Vector()); dd = (dd - t * dd.dot(t) - nw * dd.dot(nw)).normalized()
        NW.append(nw); DD.append(dd)
    base = len(allV); s_acc = 0.0
    for i, r in enumerate(rows):
        p = r[0]; nw, dd = NW[i], DD[i]; c = p + dd * Ds[i]
        allV += [c - nw * LIN, c + nw * (Gs[i] + PAST)]
        if i: s_acc += (P[i] - P[i - 1]).length
        allUV.append(s_acc)
    vote = 0.0
    for i in range(n):
        j = (i + 1) % n; a0, b0, a1 = base + 2 * i, base + 2 * i + 1, base + 2 * j
        vote += (allV[b0] - allV[a0]).cross(allV[a1] - allV[a0]).dot(-DD[i])      # normal of (a0, b0, b1, a1) vs outward (-dd)
    for i in range(n):
        j = (i + 1) % n
        a0, b0, a1, b1 = base + 2 * i, base + 2 * i + 1, base + 2 * j, base + 2 * j + 1
        allF.append((a0, b0, b1, a1) if vote > 0 else (a0, a1, b1, b0))
    flips = sum(1 for i in range(n) if ((allV[base + 2 * i + 1] - allV[base + 2 * i]).cross(allV[base + 2 * ((i + 1) % n)] - allV[base + 2 * i]).dot(-DD[i]) > 0) != (vote > 0))
    def st(v): v = sorted(v); return [round(v[0] * 1e3, 1), round(v[len(v) // 2] * 1e3, 1), round(v[-1] * 1e3, 1)]
    R['doors'][dn] = {'outline_verts': n, 'outline_m': round(L, 3), 'closed': closed, 'loops_found': len(loops), 'outer_faces': len(outer),
                      'door_skin_mm_min_med_max': st([r[4] for r in rows]), 'fus_skin_mm': st([r[6] for r in rows]), 'gap_mm': st([r[5] for r in rows]),
                      'band_depth_mm': st(Ds), 'missing_hits': miss, 'wall_normal_used': nwall, 'side_sign': sg, 'faces_against_majority': flips, 'lip_under_door_mm': LIN * 1e3, 'fus_objects': fn}
    bm.free()
# overlaps of the new bands with anything else that renders (hidden behind the skin is fine; report it)
Tb = BVHTree.FromPolygons(allV, allF); ov = {}
lo = [min(v[i] for v in allV) for i in range(3)]; hi = [max(v[i] for v in allV) for i in range(3)]
for o in sc.objects:
    if o.type != 'MESH' or o.hide_render or o.name.startswith(('CUT', 'BAKE_', 'REF_', 'BP_', 'LIVE_')): continue
    bl, bh = bbox(o)
    if any(bh[i] < lo[i] or bl[i] > hi[i] for i in range(3)): continue
    oe2 = o.evaluated_get(dg); m = oe2.to_mesh(); m.calc_loop_triangles()
    Pp = [o.matrix_world @ v.co for v in m.vertices]; Ft = [tuple(t.vertices) for t in m.loop_triangles]; oe2.to_mesh_clear()
    if not Ft: continue
    pr = Tb.overlap(BVHTree.FromPolygons(Pp, Ft))
    if pr: ov[o.name] = len(pr)
R['overlaps'] = ov; R['verts'] = len(allV); R['faces'] = len(allF)
# part 2 (interior): CAB_PartitionFwd's outboard edge pokes through the skin below the main door's forward corner (audit 'pin-hole' at
# STA 4.97 / WL 1.72: 254 px in the door view, 13 in the nose view).  Every partition vertex near the skin (r > 1.0) that is outside the
# inner skin face or < 3 mm inside it moves to 4 mm inside the inner face along the radial line.
fz = bpy.data.objects['FUS_Fuselage']; fb = wbm(fz); TF = BVHTree.FromBMesh(fb); fb.free()
PARTSAVE = MODE == 'save' and not NOINT
po = bpy.data.objects['CAB_PartitionFwd']; pm = po.data; pw = po.matrix_world; pinv = pw.inverted(); moved = []
for v in pm.vertices:
    w = pw @ v.co; r = rhat(w); rr = math.hypot(w.x, w.z - ZC)
    if rr < 1.0: continue
    org = Vector((0.0, w.y, ZC)) + r * 1.45
    l1, n1, i1, d1 = TF.ray_cast(org, -r, 0.6)
    if l1 is None: continue
    l2, n2, i2, d2 = TF.ray_cast(l1 - r * 1e-5, -r, 0.1)
    if l2 is None: continue
    ins = (l2 - w).dot(r)
    if ins < 0.003:
        nwv = l2 - r * 0.004; moved.append([round(x, 4) for x in w] + [round((nwv - w).length * 1e3, 1)])
        if PARTSAVE: v.co = pinv @ nwv
if PARTSAVE: pm.update()
R['partition_fwd'] = {'applied': PARTSAVE, 'mods': [m.type for m in po.modifiers], 'users': pm.users, 'shape_keys': bool(pm.shape_keys), 'moved': len(moved), 'max_mm': max([m[3] for m in moved] or [0]), 'verts': moved[:40], 'collections': [c.name for c in po.users_collection]}
if MODE == 'save':
    fus = bpy.data.objects['FUS_Fuselage']
    me = bpy.data.meshes.new('FUS_DoorSeals'); me.from_pydata([tuple(v) for v in allV], [], allF); me.update()
    for nm in [l.name for l in fus.data.uv_layers]:
        uv = me.uv_layers.new(name=nm)
        for poly in me.polygons:
            for li in poly.loop_indices:
                vi = me.loops[li].vertex_index; uv.data[li].uv = (allUV[vi // 2] if vi // 2 < len(allUV) else 0.0, float(vi % 2))
    for poly in me.polygons: poly.use_smooth = False
    src = bpy.data.materials.get('M_Dark')
    mt = bpy.data.materials.get('M_DoorSeal') or (src.copy() if src else bpy.data.materials.new('M_DoorSeal'))
    mt.name = 'M_DoorSeal'; mt['tex_keep'] = 1
    mt.diffuse_color = (0.03, 0.03, 0.035, 1.0); mt.roughness = 0.8; mt.metallic = 0.0      # rubber seal (M_Dark is 0.05 / 0.4)
    me.materials.append(mt)
    ob = bpy.data.objects.new('FUS_DoorSeals', me); ob['single_sided'] = 1      # exporter: back-face culled (invisible from the cabin side)
    mt.use_backface_culling = True
    for c in fus.users_collection: c.objects.link(ob)
    R['collection'] = [c.name for c in fus.users_collection]; R['material_from'] = src.name if src else 'new'
    R['mat'] = {'diffuse': [round(x, 3) for x in mt.diffuse_color], 'rough': round(mt.roughness, 3), 'metal': round(mt.metallic, 3)}
    bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True); R['out_md5'] = hashlib.md5(open(OUT, 'rb').read()).hexdigest()
json.dump(R, open(REP, 'w'), indent=1); print(json.dumps(R, indent=1))
