# DO328JET overhead: Dzus fasteners sunk in panel-edge cut-outs (the author 2026-10-22: "I believe the dzus fasteners have a cut out for every
# panel on the overhead like they do on the pedestal. Also they're the same color as the overhead panel"; reference overhead panel.jpg /
# more overhead.jpg: each Dzus head sits in a half-round notch in the panel edge, a dark gap round the head, no light ring).
# BACKGROUND, on the main file; saves <new.blend> + <new.blend>.json (base md5, counts).  Per OH_*_Panel object:
#   0. texture set OH undone on the panels (faces on M_OH_TX get their v0.96 material back by polygon index from the pre-texture backup
#      backups/DO328JET_Exterior_pre_tex_oh.blend, topology checked; slot M_OH_TX dropped; props tex_set / tex_master / oh_tex cleared)
#      - the set is re-unwrapped, re-baked and re-applied afterwards (tools/ck/oh_uv chain), so the plates get UVs round the notches;
#   1. the light receptacle ring under every Dzus head (M_OH_Nut island, v0.84n) removed;
#   2. U-notch cut into the plate (exact boolean on the plate solid only): radius RN round the head centre, open to the nearest plate edge;
#   3. the head (Dzus dome + its cut slot) lowered so its top sits TOP_BELOW under the panel face;
#   4. a dark floor (M_OH_Back) in the notch just under the head (the mounting rail), clipped to the plate outline.
# Phillips / small screws untouched.  No os.remove.
# usage: blender -b <main.blend> --factory-startup --python oh_notch_build.py -- <new.blend> [RN_mm=4.7] [TOP_BELOW_mm=0.3]
import bpy, bmesh, sys, os, json, math, hashlib, traceback, re
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; NEW = a[0]
RN = (float(a[1]) if len(a) > 1 else 4.7) / 1000.0; TOPB = (float(a[2]) if len(a) > 2 else 0.3) / 1000.0
BK = r"C:\dev\do328jet_model\backups\DO328JET_Exterior_pre_tex_oh.blend"
D = bpy.data; R = {'rn_mm': RN * 1000, 'top_below_mm': TOPB * 1000, 'panels': {}, 'warn': []}
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
def names(me): return [m.name if m else '' for m in me.materials]
def islands(bm, faces):
    fs = set(faces); seen = set(); out = []
    for f in faces:
        if f in seen: continue
        st = [f]; seen.add(f); isl = []
        while st:
            g = st.pop(); isl.append(g)
            for e in g.edges:
                for h in e.link_faces:
                    if h in fs and h not in seen: seen.add(h); st.append(h)
        out.append(isl)
    return out
def clip(poly, a, b):            # keep the left side of a->b (poly CCW)
    out = []; n = len(poly)
    def side(p): return (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])
    for i in range(n):
        p, q = poly[i], poly[(i + 1) % n]; sp, sq = side(p), side(q)
        if sp >= 0: out.append(p)
        if (sp >= 0) != (sq >= 0):
            t = sp / (sp - sq); out.append((p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])))
    return out
def area2(poly): return sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1] for i in range(len(poly))) / 2
def capsule(c, u, L, r, nseg=16):
    px, py = -u[1], u[0]; e = (c[0] + u[0] * L, c[1] + u[1] * L); pts = []
    for k in range(nseg + 1):                                   # far end semicircle
        t = -math.pi / 2 + math.pi * k / nseg; ct, st = math.cos(t), math.sin(t)
        pts.append((e[0] + r * (u[0] * ct + px * st), e[1] + r * (u[1] * ct + py * st)))
    for k in range(nseg + 1):                                   # head end semicircle
        t = math.pi / 2 + math.pi * k / nseg; ct, st = math.cos(t), math.sin(t)
        pts.append((c[0] + r * (u[0] * ct + px * st), c[1] + r * (u[1] * ct + py * st)))
    return pts if area2(pts) > 0 else pts[::-1]
try:
    bpy.context.scene.frame_set(0); R['base_md5'] = md5(D.filepath)
    PAN = sorted([o for o in D.objects if o.type == 'MESH' and o.name.startswith('OH_') and o.name.endswith('_Panel')], key=lambda o: o.name)
    # ---- 0. undo the texture assignment (original materials by polygon index from the pre-texture backup)
    want = [o.data.name for o in PAN if 'M_OH_TX' in names(o.data)]
    with D.libraries.load(BK, link=False) as (src, dst):
        LN = [n for n in src.meshes if n in want]; dst.meshes = list(LN)
    BKM = {n: m for n, m in zip(LN, dst.meshes)}                            # requested order = LN (not 'want')
    for o in PAN:
        me = o.data; nm = names(me)
        if 'M_OH_TX' not in nm: continue
        bm_ = BKM.get(me.name)
        if bm_ is None or len(bm_.polygons) != len(me.polygons): raise RuntimeError('backup mesh mismatch ' + o.name)
        if [len(p.vertices) for p in bm_.polygons] != [len(p.vertices) for p in me.polygons]: raise RuntimeError('backup topology mismatch ' + o.name)
        bn = names(bm_); k = nm.index('M_OH_TX'); idx = {n: i for i, n in enumerate(nm)}; nrev = 0
        for p, q in zip(me.polygons, bm_.polygons):
            if p.material_index == k:
                n0 = re.sub(r'\.\d{3}$', '', bn[q.material_index])          # the appended backup mesh brings 'M_OH_Panel.001' etc.
                if n0 not in idx: me.materials.append(D.materials[n0]); nm.append(n0); idx[n0] = len(nm) - 1
                p.material_index = idx[n0]; nrev += 1
        if any(p.material_index == k for p in me.polygons): raise RuntimeError('M_OH_TX left on ' + o.name)
        if k == len(nm) - 1: me.materials.pop(index=k)
        for pr in ('tex_set', 'tex_master', 'oh_tex'):
            if pr in o.keys(): del o[pr]
        R['panels'].setdefault(o.name, {})['tex_reverted'] = nrev
    for m in dst.meshes: D.meshes.remove(m)
    for m in [m for m in D.materials if re.search(r'\.\d{3}$', m.name) and m.users == 0]: D.materials.remove(m)
    for pr in ('oh_tex',):
        for o in PAN:
            if pr in o.keys(): del o[pr]
    # ---- per panel
    sc = bpy.context.scene
    for o in PAN:
        me = o.data; nm = names(me)
        if 'M_OH_Dzus' not in nm: continue
        iDz, iSl = nm.index('M_OH_Dzus'), nm.index('M_OH_Slot') if 'M_OH_Slot' in nm else -1
        iNut = nm.index('M_OH_Nut') if 'M_OH_Nut' in nm else -1
        pmat = [i for i, n in enumerate(nm) if n in ('M_OH_Panel', 'M_OH_PanelBlack')]
        if 'M_OH_Back' not in nm: me.materials.append(D.materials['M_OH_Back']); nm.append('M_OH_Back')
        iBack = nm.index('M_OH_Back')
        bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
        plate = [f for f in bm.faces if f.material_index in pmat]
        R3 = o.matrix_world.to_3x3(); f0 = max(plate, key=lambda f: f.calc_area())
        nL = f0.normal.copy() if (R3 @ f0.normal).z < 0 else -f0.normal     # the crew side faces down (world -Z), as in _oh_uv_build.py
        fz = [f for f in plate if f.normal.dot(nL) > 0.9]; front = max(fz, key=lambda f: f.calc_area())
        hF = front.verts[0].co.dot(nL)
        bz = [f for f in plate if f.normal.dot(nL) < -0.9]; hB = max(bz, key=lambda f: f.calc_area()).verts[0].co.dot(nL) if bz else hF - 0.0032
        e1 = nL.orthogonal().normalized(); e2 = nL.cross(e1)
        to2 = lambda v: (v.dot(e1), v.dot(e2))
        fzs = set(fz); BE = []                                            # boundary edges of the whole front (outline + display holes)
        for f in fz:
            fc = Vector(to2(f.calc_center_median()))
            for e in f.edges:
                if sum(1 for g in e.link_faces if g in fzs) == 1:
                    p, q = Vector(to2(e.verts[0].co)), Vector(to2(e.verts[1].co)); ab = q - p
                    nrm = Vector((ab.y, -ab.x)).normalized()
                    if nrm.dot((p + q) / 2 - fc) < 0: nrm = -nrm                # outward = away from the face it bounds
                    BE.append((p, q, nrm))
        # heads: islands of Dzus (+ slot) faces that contain a Dzus face
        hf = [f for f in bm.faces if f.material_index in (iDz, iSl)]
        heads = [isl for isl in islands(bm, hf) if any(f.material_index == iDz for f in isl)]
        rings = islands(bm, [f for f in bm.faces if f.material_index == iNut]) if iNut >= 0 else []
        info = {'heads': len(heads), 'rings_removed': 0, 'boundary_edges': len(BE), 'notches': []}
        cut_polys = []; floors = []; kill = set(); drops = []
        for isl in heads:
            vs = {v for f in isl for v in f.verts}
            c3 = sum((v.co for v in vs), Vector()) / len(vs); c2 = to2(c3)
            top = max(v.co.dot(nL) for v in vs); base = min(v.co.dot(nL) for v in vs)
            drop = (top - hF) + TOPB
            drops.append((vs, drop))
            for rg in rings:                                   # receptacle ring under this head
                rc = sum((v.co for f in rg for v in f.verts), Vector()) / sum(len(f.verts) for f in rg)
                if (Vector(to2(rc)) - Vector(c2)).length < 0.0015: kill.update(rg); info['rings_removed'] += 1
            # nearest boundary edge -> notch direction
            best = None; near = []
            for p, q, nrm in BE:
                ab = q - p; t = max(0.0, min(1.0, (Vector(c2) - p).dot(ab) / max(ab.length_squared, 1e-12))); pt = p + ab * t
                d = (Vector(c2) - pt).length
                if best is None or d < best[0]: best = (d, pt, nrm)
                if d < RN + 0.001: near.append((p, q, nrm))
            d, pt, nrm = best
            u = (pt - Vector(c2)).normalized() if d > 0.0005 else nrm
            if u.dot(nrm) < 0.5: u = nrm
            Lc = d + RN + 0.002
            cap = capsule(c2, (u.x, u.y), Lc, RN)
            cut_polys.append(cap)
            fl = cap
            for p, q, nr_ in near:                              # floor stays inside the plate: clip by every edge line within reach
                tng = Vector((-nr_.y, nr_.x))                     # left of p->p+tng is the inside (opposite the outward normal)
                fl = clip(fl, (p.x, p.y), (p.x + tng.x, p.y + tng.y))
            floors.append((fl, base - drop - 0.00005))
            info['notches'].append({'c_mm': [round(c2[0] * 1000, 2), round(c2[1] * 1000, 2)], 'edge_d_mm': round(d * 1000, 2), 'drop_mm': round(drop * 1000, 2)})
        # 1. rings out
        bmesh.ops.delete(bm, geom=list(kill), context='FACES')
        # 3. heads down
        for vs, drop in drops:
            for v in vs: v.co -= nL * drop
        # 2. plate apart -> exact boolean in a scratch object
        plate = [f for f in bm.faces if f.material_index in pmat]
        pm_ = D.meshes.new('_notch_plate'); bmp = bmesh.new()
        vmap = {}
        for f in plate:
            for v in f.verts:
                if v not in vmap: vmap[v] = bmp.verts.new(v.co)
        for f in plate:
            nf = bmp.faces.new([vmap[v] for v in f.verts]); nf.material_index = f.material_index; nf.smooth = False
        bmp.to_mesh(pm_); bmp.free()
        for m_ in me.materials: pm_.materials.append(m_)
        bmesh.ops.delete(bm, geom=plate, context='FACES')
        po = D.objects.new('_notch_plate', pm_); sc.collection.objects.link(po); po.matrix_world = o.matrix_world.copy()
        cm = D.meshes.new('_notch_cut'); bmc = bmesh.new()
        z0, z1 = hB - 0.001, hF + 0.001
        for cap in cut_polys:
            lo = [bmc.verts.new(e1 * x + e2 * y + nL * z0) for x, y in cap]; hi = [bmc.verts.new(e1 * x + e2 * y + nL * z1) for x, y in cap]
            fb = bmc.faces.new(lo[::-1]); ft = bmc.faces.new(hi)
            for i in range(len(cap)): bmc.faces.new([lo[i], lo[(i + 1) % len(cap)], hi[(i + 1) % len(cap)], hi[i]])
        for f in bmc.faces: f.material_index = pmat[0]
        bmesh.ops.recalc_face_normals(bmc, faces=bmc.faces)
        bmc.to_mesh(cm); bmc.free()
        for m_ in me.materials: cm.materials.append(m_)
        co = D.objects.new('_notch_cut', cm); sc.collection.objects.link(co); co.matrix_world = o.matrix_world.copy()
        mo = po.modifiers.new('notch', 'BOOLEAN'); mo.operation = 'DIFFERENCE'; mo.solver = 'EXACT'; mo.object = co
        if hasattr(mo, 'material_mode'): mo.material_mode = 'INDEX'
        dg = bpy.context.evaluated_depsgraph_get(); ev = po.evaluated_get(dg); res = bpy.data.meshes.new_from_object(ev)
        for f in res.polygons: f.use_smooth = False
        nfp = len(res.polygons)
        D.objects.remove(po); D.objects.remove(co); D.meshes.remove(pm_); D.meshes.remove(cm)
        # merge the cut plate back (same material slot list -> indices valid)
        bm2 = bmesh.new(); bm2.from_mesh(res)
        vm2 = {}
        for v in bm2.verts: vm2[v] = bm.verts.new(v.co)
        for f in bm2.faces:
            try: nf = bm.faces.new([vm2[v] for v in f.verts]); nf.material_index = f.material_index; nf.smooth = False
            except ValueError: R['warn'].append('dup face %s' % o.name)
        bm2.free(); D.meshes.remove(res)
        # 4. floors
        nfl = 0
        for fl, h in floors:
            if len(fl) < 3 or abs(area2(fl)) < 1e-8: continue
            vv = [bm.verts.new(e1 * x + e2 * y + nL * h) for x, y in fl]
            f = bm.faces.new(vv if area2(fl) > 0 else vv[::-1]); f.material_index = iBack; f.smooth = False
            if f.normal.dot(nL) < 0: f.normal_flip()
            nfl += 1
        bmesh.ops.remove_doubles(bm, verts=[v for v in bm.verts if v.is_valid and not v.link_faces], dist=0.0)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
        bm.to_mesh(me); bm.free(); me.update()
        info.update(plate_faces_after=nfp, floors=nfl, faces=len(me.polygons))
        o['dzus_notch'] = 'RN %.1f mm, top %.1f mm below the face (2026-10-22)' % (RN * 1000, TOPB * 1000)
        R['panels'].setdefault(o.name, {}).update(info)
    R['ok'] = True
    if os.path.normcase(os.path.dirname(NEW)) != os.path.normcase(os.path.dirname(D.filepath)): raise RuntimeError('new file must sit next to the main file')
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=NEW); R['new_md5'] = md5(NEW)
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-3000:]
json.dump(R, open(NEW + '.json', 'w'), indent=1); print('OH_NOTCH_DONE', R.get('ok'), R.get('err', '')[-300:])
