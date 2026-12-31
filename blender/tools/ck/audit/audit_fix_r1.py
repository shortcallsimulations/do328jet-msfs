# Exterior audit fixes r1 - REVIEW build (2026-11-12; the author: "you can start that now"), background on the main file, saves a COPY
# (compressed, base / new md5 for tools\ck\v112\_v112_swap.py).  Main never saved.  Findings: claude/exterior_audit_r1.md,
# per-face plan tools\ck\audit\fix_plan_r1.json.
#   blender -b <main> --python audit_fix_r1.py -- <out.blend>
# A  ENG_Cases_L/R: the 128 M_Inside faces that sit exactly on ENG_FanStatic's M_DuctLiner ring (same vertices, back to back, both
#    double-sided -> flicker down the inlet) move 1 mm radially out, behind the liner (r1b; r1 deleted them, which opened the shell).
# B  FUS_WinScrews_L/R: screw islands with an outward face lying in the retainer / skin plane (< 0.3 mm) move 0.4 mm out along that
#    surface's normal.
# C  FUS_Fuselage: the skin faces lying on FUS_WinRetainer_L/R (1 + 1) and under FUS_DorsalQuad (3) move 0.4 mm away from the part on top.
# D  same-winding duplicate faces (same corners to 0.01 mm, normals agree): the smaller copy is deleted (back-to-back pairs = thin
#    double-walled parts, kept).
# E  zero-area faces (world area < 0.01 mm2) deleted (faces only; edges / vertices still used by other faces stay).
# r1b: D / E keep the exporter's single-sided test (closed_outward) unchanged per object - a delete that would open a closed shell is
#    redone as a collapse (dissolve_degenerate) or skipped; the glass shells (GLASS_Cockpit / GLASS_Cabin) are left alone (opening the
#    cockpit shell dropped the windshield's outer / inner material split in the export).
# Not touched (not visible problems): rudder spring / trim tab caps, brake-bay jamb / panel, flap canoe caps (back-to-back, single-sided
# or internal joint faces that separate when the parts move), same-material pairs (MLG shock / arm, NLG lever / rod, hatch / handle),
# MLG leg / well liner (0.4 cm2 inside the bay), DOOR_MainRails_L (scaled to zero until the door opens).
import bpy, bmesh, sys, json, hashlib, time, traceback
import numpy as np
from mathutils import Vector
from mathutils.kdtree import KDTree
from mathutils.bvhtree import BVHTree
OUT = sys.argv[sys.argv.index('--') + 1:][0]
R = {'src': bpy.data.filepath, 't0': time.strftime('%H:%M:%S')}
def _md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
R['base_md5'] = _md5(bpy.data.filepath)
sc = bpy.context.scene; sc.frame_set(0)
O = bpy.data.objects
def bm_of(o):
    if o.data.users > 1: raise RuntimeError(o.name + ' mesh shared')
    if len(o.modifiers): raise RuntimeError(o.name + ' has modifiers')
    bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table(); return bm
def put(o, bm):
    bm.to_mesh(o.data); o.data.update(); bm.free()
def wface(o, bm):
    M = o.matrix_world; N3 = M.inverted_safe().transposed().to_3x3()
    C = np.array([tuple(M @ f.calc_center_median()) for f in bm.faces]); Nn = np.array([tuple((N3 @ f.normal).normalized()) for f in bm.faces])
    def warea(f):
        if len(f.loops) < 3: return 0.0
        p0 = M @ f.loops[0].vert.co; acc = Vector((0.0, 0.0, 0.0))
        for l in f.loops[1:-1]: acc += (M @ l.vert.co - p0).cross(M @ l.link_loop_next.vert.co - p0)
        return acc.length * 0.5
    A = np.array([warea(f) for f in bm.faces])
    return C, Nn, A
def closed_outward(me):
    # = msfs_export.py: every edge used by exactly two loops and positive signed volume -> exported single-sided (_SS materials)
    ne = len(me.edges); nl = len(me.loops)
    if ne == 0 or nl == 0: return False
    le = np.zeros(nl, dtype=np.int64); me.loops.foreach_get('edge_index', le)
    if not np.all(np.bincount(le, minlength=ne) == 2): return False
    co = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    me.calc_loop_triangles(); nt = len(me.loop_triangles)
    tv = np.zeros(nt * 3, dtype=np.int64); me.loop_triangles.foreach_get('vertices', tv); tv = tv.reshape(-1, 3)
    return bool(np.einsum('ij,ij->i', co[tv[:, 0]], np.cross(co[tv[:, 1]], co[tv[:, 2]])).sum() / 6.0 > 0)
GUARD = {}
def guarded(o, fn):
    """run fn(bm) on o's mesh; if the exporter's single-sided test (closed_outward) would flip, retry zero-area removal as a collapse
    (dissolve_degenerate keeps the shell closed); if it still flips, leave the object untouched"""
    me = o.data; before = closed_outward(me); keep = me.copy()
    bm = bm_of(o); n = fn(bm, False); put(o, bm)
    if closed_outward(me) == before: GUARD[o.name] = ('ok', before); return n
    o.data = keep.copy(); bpy.data.meshes.remove(me); me = o.data
    bm = bm_of(o); n = fn(bm, True); put(o, bm)
    if closed_outward(me) == before: GUARD[o.name] = ('collapse', before); return n
    o.data = keep.copy(); bpy.data.meshes.remove(me); GUARD[o.name] = ('skipped', before); return 0
def keyof(o, f):
    M = o.matrix_world
    return tuple(sorted(tuple(int(round(c * 1e4)) for c in (M @ v.co)) for v in f.verts))   # 0.1 mm grid, as the audit
try:
    # ---- A: fan-case ring ----
    R['A'] = {}
    for s in ('L', 'R'):
        oc, of = O['ENG_Cases_' + s], O['ENG_FanStatic_' + s]
        bc, bf = bm_of(oc), bm_of(of)
        kf = {keyof(of, f) for f in bf.faces}
        ring = [f for f in bc.faces if keyof(oc, f) in kf and oc.material_slots[f.material_index].material.name == 'M_Inside']
        bf.free()
        if len(ring) != 128: raise RuntimeError('ENG_Cases_%s ring faces %d (expected 128)' % (s, len(ring)))
        # r1b: moved 1 mm radially OUT (behind the liner) instead of deleted - deleting opened the closed case shell (exporter single-sided test)
        Mc = oc.matrix_world; Mci = Mc.inverted(); vs = {v for f in ring for v in f.verts}
        W = [Mc @ v.co for v in vs]; ax_x = 0.5 * (min(w.x for w in W) + max(w.x for w in W)); ax_z = 0.5 * (min(w.z for w in W) + max(w.z for w in W))
        before = closed_outward(oc.data)
        for v, w in zip(vs, W):
            d = Vector((w.x - ax_x, 0.0, w.z - ax_z)); d.normalize(); v.co = Mci @ (w + d * 0.001)
        put(oc, bc); R['A'][oc.name] = {'faces': len(ring), 'verts': len(vs), 'axis_bl_wl': [round(ax_x, 3), round(ax_z, 3)], 'closed_same': closed_outward(oc.data) == before}
        if closed_outward(oc.data) != before: raise RuntimeError('ENG ring move changed closedness')
        oc['audit_fix'] = 'v1.57 audit r1b: 128 M_Inside faces on the FanStatic duct-liner ring moved 1 mm out behind the liner (z-fight down the inlet)'
    # ---- B: screw heads ----
    R['B'] = {}
    for s in ('L', 'R'):
        osw = O['FUS_WinScrews_' + s]; surf = [O['FUS_WinRetainer_' + s], O['FUS_Fuselage']]
        deps = bpy.context.evaluated_depsgraph_get()
        bvs = [(so, BVHTree.FromObject(so, deps), so.matrix_world, so.matrix_world.inverted_safe()) for so in surf]
        bm = bm_of(osw); M = osw.matrix_world; Mi = M.inverted_safe(); N3 = Mi.transposed().to_3x3()
        lab = [-1] * len(bm.faces); nl = 0
        for f in bm.faces:
            if lab[f.index] >= 0: continue
            st = [f]; lab[f.index] = nl
            while st:
                g = st.pop()
                for e in g.edges:
                    for h in e.link_faces:
                        if lab[h.index] < 0: lab[h.index] = nl; st.append(h)
            nl += 1
        move = {}
        for f in bm.faces:
            if f.calc_area() <= 0: continue
            c = M @ f.calc_center_median(); n = (N3 @ f.normal).normalized()
            for so, bvh, SM, SMi in bvs:
                loc, sn, idx, d = bvh.find_nearest(SMi @ c)
                if loc is None: continue
                loc = SM @ loc; sn = (SMi.transposed().to_3x3() @ sn).normalized()
                if n.dot(sn) < 0.98: continue   # head faces looking the same way as the surface (z-fight); undersides touching it are not
                off = (c - loc).dot(sn)
                if abs(off) < 0.0003 and (c - loc).length < 0.002:
                    move.setdefault(lab[f.index], sn.copy()); break
        nv = 0
        for il, sn in move.items():
            dv = Mi.to_3x3() @ (sn * 0.0004)
            vs = {v for f in bm.faces if lab[f.index] == il for v in f.verts}
            for v in vs: v.co += dv
            nv += len(vs)
        put(osw, bm); R['B'][osw.name] = {'islands': nl, 'moved_islands': len(move), 'verts': nv}
        if not move: raise RuntimeError('no screw heads found on ' + osw.name)
        osw['audit_fix'] = 'v1.57 audit r1: %d screw heads in the retainer / skin plane moved 0.4 mm out' % len(move)
    # ---- C: skin under the retainers / dorsal quad ----
    R['C'] = {}
    of = O['FUS_Fuselage']; bm = bm_of(of); M = of.matrix_world; Mi = M.inverted_safe()
    C0, N0, A0 = wface(of, bm)
    kd = KDTree(len(C0))
    for i, c in enumerate(C0): kd.insert(c, i)
    kd.balance(); vmove = {}
    for pn, expect in (('FUS_WinRetainer_L', 1), ('FUS_WinRetainer_R', 1), ('FUS_DorsalQuad', 3)):
        po = O[pn]; pb = bm_of(po); Cp, Np, Ap = wface(po, pb); pb.free(); hit = set()
        for j in range(len(Cp)):
            if Ap[j] <= 1e-6: continue
            for co, i, d in kd.find_range(Cp[j], 0.0006):
                if A0[i] <= 1e-6 or abs(float(np.dot(N0[i], Np[j]))) < 0.98 or abs(float(np.dot(C0[i] - Cp[j], Np[j]))) > 3e-4: continue
                hit.add(i)
                out = Vector(Np[j]) if float(np.dot(Np[j], Cp[j] - np.array([0.0, Cp[j][1], 2.55]))) > 0 else -Vector(Np[j])   # partner's outward side
                for v in bm.faces[i].verts: vmove[v.index] = -out
        if len(hit) != expect: raise RuntimeError('%s skin faces %d (expected %d)' % (pn, len(hit), expect))
        R['C'][pn] = len(hit)
    for vi, dn in vmove.items(): bm.verts[vi].co += Mi.to_3x3() @ (dn * 0.0004)
    put(of, bm); R['C']['verts'] = len(vmove)
    of['audit_fix'] = 'v1.57 audit r1: skin under the window retainers (1 + 1 faces) and the dorsal quad (3) moved 0.4 mm in'
    # ---- D: same-winding duplicate faces ----
    # (min, max): same-winding duplicates from fix_plan_r1.json .. all duplicates the audit counted (back-to-back copies go only when zero-area)
    DUP = {'BAY_O2_Gauge1_Dial': (46, 46), 'BAY_O2_Gauge2_Dial': (31, 31), 'DOOR_MainFlipStepUnder_L': (4, 4), 'EMP_DorsalFin': (1, 1),
           'MLG_Bay_L': (9, 17), 'MLG_Bay_R': (11, 19), 'MLG_Leg_L': (92, 97), 'MLG_Leg_R': (96, 102), 'WING_Main': (1, 20)}
    R['D'] = {}
    for n, expect in DUP.items():
        o = O[n]
        def fD(bm, collapse, o=o, n=n, expect=expect):
            C, Nn, A = wface(o, bm); groups = {}
            for f in bm.faces: groups.setdefault(keyof(o, f), []).append(f.index)
            dele = []
            for k, L in groups.items():
                if len(L) < 2: continue
                L = sorted(L, key=lambda i: (-A[i], i)); keep = [L[0]]
                for i in L[1:]:
                    if any(float(np.dot(Nn[i], Nn[j])) > 0.5 for j in keep) or A[i] < 1e-8: dele.append(i)
                    else: keep.append(i)
            if not expect[0] <= len(dele) <= expect[1]: raise RuntimeError('%s duplicates %d (expected %s)' % (n, len(dele), expect))
            bmesh.ops.delete(bm, geom=[bm.faces[i] for i in dele], context='FACES'); return len(dele)
        R['D'][n] = guarded(o, fD)
    # ---- E: zero-area faces ----
    DEG = ['BAY_HydA_GaugeA_Dial', 'BAY_HydA_Structure', 'BAY_HydB_GaugeB_Dial', 'BAY_HydB_GaugeEP_Dial', 'BAY_HydB_Structure', 'BAY_LPAir_Recess',
           'BAY_O2_Gauge1_Dial', 'BAY_O2_Gauge2_Dial', 'BAY_O2_Structure', 'DOOR_HydA_L', 'DOOR_HydB_R', 'EMP_DeiceBoot_HT', 'EMP_Elevator_L',
           'EMP_HornHeater_Elev_L', 'EMP_HornHeater_Elev_R', 'EMP_HT', 'EMP_Rudder', 'HATCH_TypeIII_L', 'MLG_Bay_L',
           'MLG_Bay_R', 'MLG_Leg_L', 'MLG_Leg_R', 'PYL_FlapFairing_L', 'PYL_FlapFairing_R', 'WING_Flap_L', 'WING_Flap_R', 'WING_Main',
           'WING_SplNose_Roll_L', 'WING_SplNose_Roll_R', 'WING_SplSlotSeal_L', 'WING_SplSlotSeal_R']
    R['E'] = {}
    for n in DEG:
        o = O[n]
        def fE(bm, collapse, o=o):
            C, Nn, A = wface(o, bm); bad = [bm.faces[i] for i in np.nonzero(A < 1e-8)[0]]
            if not bad: return 0
            if collapse:
                es = list({e for f in bad for e in f.edges}); bmesh.ops.dissolve_degenerate(bm, dist=1e-5, edges=es)
            else: bmesh.ops.delete(bm, geom=bad, context='FACES')
            return len(bad)
        R['E'][n] = guarded(o, fE)
    R['E_total'] = sum(R['E'].values())
    R['guard'] = GUARD
    if R['E_total'] < 1500: raise RuntimeError('zero-area total %d looks low' % R['E_total'])
    for _me in [m for m in bpy.data.meshes if m.users == 0]: bpy.data.meshes.remove(_me)
    for n in set(DUP) | set(DEG): O[n]['audit_clean'] = 'v1.57 audit r1: duplicate (same winding) / zero-area faces removed'
    bpy.ops.wm.save_as_mainfile(filepath=OUT, copy=True, compress=True, relative_remap=False)
    R['new_md5'] = _md5(OUT); R['ok'] = True
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-2500:]
json.dump(R, open(OUT + '.json', 'w'), indent=1); print('AUDIT_FIX', R.get('ok'))
