"""DO328JET cln r1c (2026-10-29; r1c: + fin cap over rudder cap; r1b: any face in range counts, louvre +0.3, wheel / brake / label / radome-rubber pairs added): exterior clean-up (the author 10-29: "Go ahead and do the handles and cleanup").
Audit re-run on the handle candidate (ext_audit.py -> _stage\audit_ext2, cloud ean1 / ean2): the seal bands (v1.49.4) took the door / hatch
see-through from ~8.8 k px to ~0.7 k (left: sill floor edges + the main-door corner pinhole = interior, next interior build).  This pass:
1. Coplanar (< 0.25 mm) faces of DIFFERENT materials (z-fight) are separated: the face set that should not show moves 0.6 mm back along
   its normal, or the detail that should show moves 0.6 mm out (vertices of the selected faces; neighbours stretch < 0.6 mm):
     ENG_Cases_L/R  M_Inside behind M_HotMetal (disc at STA 9.444)       NLG_Wheel_L/R  M_Bronze bushing out of M_Wheel
     MLG_DoorLower_L/R  M_Alu out of M_Blockout                          BAY_*_Jamb  M_BayJamb behind FUS_BellyQuad skin
     EMP_Rudder  M_Control behind EMP_Fin at the cap                     FUS_RadomeHingeFittings  M_WiperRubber out of NLG_Bay
     WING_AilFairingAft_*  M_Control behind WING_AilFairingFwd_* (horn / tab-link fairings)
2. Thin decal-like layers < 0.45 mm off the skin raised to ~1.0 mm (+0.6 mm): LIGHT_Emergency lenses, NAC_InletLouvre_L/R.
3. Bay openings: FUS_BellyQuad's cut walls round the hydraulic / O2 / LP-air / brake bays (138 faces, M_DoorEdge since zf3) ->
   M_BaySeal (new, dark rubber 0.03, rough 0.8, tex_keep) as in the walkaround photos.
Usage: blender -b <in.blend> --factory-startup --python fix_cleanup.py -- <check|save> [out.blend] <report.json>
"""
import bpy, bmesh, sys, json, math, hashlib
from mathutils import Vector
from mathutils.bvhtree import BVHTree
argv = sys.argv[sys.argv.index('--') + 1:]
MODE = argv[0]; OUT = argv[1] if MODE == 'save' else None; REP = argv[-1]
sc = bpy.context.scene; vl = bpy.context.view_layer; sc.frame_set(0); vl.update()
R = {'mode': MODE, 'ops': [], 'warn': []}
def wbm(o):
    bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world); bm.normal_update(); bm.faces.ensure_lookup_table(); bm.verts.ensure_lookup_table(); return bm
def mats_of(o): return [s.material.name if s.material else None for s in o.material_slots]
def coplanar_faces(A, ma, B, mb, tol):
    """indices of A's faces (material ma) lying on a same-facing face of B (material mb) within tol"""
    ba = wbm(A); bb = ba if A == B else wbm(B); T = BVHTree.FromBMesh(bb)
    mA, mB = mats_of(A), mats_of(B); hit = []; dmax = 0.0
    for f in ba.faces:
        if mA[f.material_index] != ma: continue
        c = f.calc_center_median(); best = None
        for loc, n, idx, d in T.find_nearest_range(c, tol):       # r1b: any matching face in range (r1 looked at the nearest only)
            if A == B and idx == f.index: continue
            g = bb.faces[idx]
            if mB[g.material_index] != mb or g.normal.dot(f.normal) < 0.99: continue
            if best is None or d < best: best = d
        if best is None: continue
        hit.append(f.index); dmax = max(dmax, best)
    ba.free()
    if bb is not ba and A != B: bb.free()
    return hit, dmax
def move_faces(A, fidx, dist, split=False):
    """move the vertices of A's faces fidx by dist along their (averaged, world) face normals (split=True: detach them first, for
    duplicate faces that share their vertices with the face they lie on)"""
    mw = A.matrix_world; iw = mw.inverted(); n3 = mw.to_3x3()
    bm = bmesh.new(); bm.from_mesh(A.data); bm.faces.ensure_lookup_table(); bm.normal_update()
    if split:
        sel = [bm.faces[i] for i in fidx]
        bmesh.ops.split(bm, geom=sel + list({e for f in sel for e in f.edges}) + list({v for f in sel for v in f.verts}), use_only_faces=False)
        bm.faces.ensure_lookup_table(); bm.verts.ensure_lookup_table(); bm.normal_update()
    acc = {}
    for i in fidx:
        f = bm.faces[i]; nw = (n3 @ f.normal).normalized()
        for v in f.verts: acc.setdefault(v.index, Vector()); acc[v.index] += nw
    bm.verts.ensure_lookup_table()
    for vi, nsum in acc.items():
        v = bm.verts[vi]; w = mw @ v.co; v.co = iw @ (w + nsum.normalized() * dist)
    bm.to_mesh(A.data); bm.free(); A.data.update(); return len(acc)
def op(an, ma, bn, mb, dist, tol=2.5e-4, why=''):
    A = bpy.data.objects.get(an); B = bpy.data.objects.get(bn)
    if not (A and B): R['warn'].append('missing %s / %s' % (an, bn)); return
    f, d0 = coplanar_faces(A, ma, B, mb, tol)
    keep = A.data.copy(); nv = move_faces(A, f, dist) if f else 0; split = False
    f2, d2 = coplanar_faces(A, ma, B, mb, tol)
    if A == B and f and len(f2) > len(f) // 2:          # shared vertices: undo, detach the face set, move again
        old = A.data; A.data = keep; bpy.data.meshes.remove(old); keep = None
        nv = move_faces(A, f, dist, split=True); split = True; f2, d2 = coplanar_faces(A, ma, B, mb, tol)
    if keep is not None: bpy.data.meshes.remove(keep)
    R['ops'].append({'A': an, 'ma': ma, 'B': bn, 'mb': mb, 'faces': len(f), 'verts_moved': nv, 'dist_mm': dist * 1e3, 'max_sep_before_mm': round(d0 * 1e3, 3),
                     'left_after': len(f2), 'split': split, 'why': why})
OFF = 0.0006
# 1. z-fight pairs
for s in ('L', 'R'):
    op('ENG_Cases_%s' % s, 'M_Inside', 'ENG_Cases_%s' % s, 'M_HotMetal', -OFF, why='duplicate disc at STA 9.444: hot-metal face shows')
    op('NLG_Wheel_%s' % s, 'M_Bronze', 'NLG_Wheel_%s' % s, 'M_Wheel', +OFF, why='bronze hub bushing on the wheel face')
    op('MLG_DoorLower_%s' % s, 'M_Alu', 'MLG_DoorLower_%s' % s, 'M_Blockout', +OFF, why='alu strip on the door skin')
    op('WING_AilFairingAft_Horn_%s' % s, 'M_Control', 'WING_AilFairingFwd_Horn_%s' % s, 'M_Blockout', -OFF, why='horn fairing halves meet flush')
    op('WING_AilFairingAft_TabLink_%s' % s, 'M_Control', 'WING_AilFairingFwd_TabLink_%s' % s, 'M_Blockout', -OFF, why='tab-link fairing halves meet flush')
for j in ('BAY_HydA_Jamb', 'BAY_HydB_Jamb', 'BAY_Brake_Jamb', 'BAY_O2_Jamb', 'BAY_LPAir_Jamb'):
    op(j, 'M_BayJamb', 'FUS_BellyQuad', 'M_Blockout', -OFF, why='jamb lip under the belly skin')
op('EMP_Rudder', 'M_Control', 'EMP_Fin', 'M_Blockout', -OFF, why='rudder cap face under the fin cap')
op('EMP_Fin', 'M_Blockout', 'EMP_Rudder', 'M_Control', +OFF, why='r1c: fin cap faces 0.21 mm over the rudder cap -> 0.8 mm')
op('FUS_RadomeHingeFittings', 'M_WiperRubber', 'NLG_Bay', 'M_BayPrimer', +OFF, why='rubber pads on the NLG bay wall')
# 2. thin layers -> ~1 mm
op('LIGHT_Emergency', 'M_LightLens', 'FUS_Fuselage', 'M_Blockout', +OFF, tol=4.5e-4, why='lens 0.39 mm off the skin -> ~1.0 mm')
for s in ('L', 'R'):
    # r1b: +0.3 only (its own paint frame sits 0.76 mm above the dark slots: +0.6 brought them within 0.16 mm of it)
    op('NAC_InletLouvre_%s' % s, 'M_Dark', 'NAC_InletCowl_%s' % s, 'M_NacPaint', +0.0003, tol=4.5e-4, why='louvre 0.33 mm off the cowl -> ~0.63 mm (0.46 under its frame)')
# r1b additions (audit after r1): wheel / brake / shock-strut decals and the radome hinge rubber on the fuselage
for s in ('L', 'R'):
    op('MLG_WheelIn_%s' % s, 'M_Stainless', 'MLG_WheelIn_%s' % s, 'M_Wheel', +OFF, why='stainless hub ring on the wheel face')
    op('MLG_WheelOut_%s' % s, 'M_Stainless', 'MLG_WheelOut_%s' % s, 'M_Wheel', +OFF, why='stainless hub ring on the wheel face')
    op('MLG_Brakes_%s' % s, 'M_Chrome', 'MLG_Brakes_%s' % s, 'M_GearPaint', +OFF, why='chrome parts on the brake housing')
    op('MLG_ShockCyl_%s' % s, 'M_Label', 'MLG_ShockCyl_%s' % s, 'M_ConnRed', +OFF, why='label on the shock cylinder')
op('FUS_RadomeHingeFittings', 'M_WiperRubber', 'FUS_Fuselage', 'M_BayPrimer', +OFF, why='rubber pads on the fuselage bay primer')
# 3. bay opening walls -> dark rubber seal
bq = bpy.data.objects['FUS_BellyQuad']; mats = mats_of(bq)
ms = bpy.data.materials.get('M_BaySeal')
if ms is None:
    ms = bpy.data.materials.new('M_BaySeal'); ms.diffuse_color = (0.03, 0.03, 0.032, 1.0); ms.roughness = 0.8; ms.metallic = 0.0; ms['tex_keep'] = 1
if 'M_DoorEdge' in mats:
    ei = mats.index('M_DoorEdge'); bq.data.materials[ei] = ms
    R['bay_seal'] = {'faces': sum(1 for p in bq.data.polygons if p.material_index == ei), 'slot': ei}
else: R['warn'].append('FUS_BellyQuad has no M_DoorEdge')
# what else uses M_DoorEdge (unchanged) - for the record
R['doordedge_users'] = sorted({o.name for o in bpy.data.objects if o.type == 'MESH' and any(s.material and s.material.name == 'M_DoorEdge' for s in o.material_slots)})[:30]
if MODE == 'save':
    bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True); R['out_md5'] = hashlib.md5(open(OUT, 'rb').read()).hexdigest()
json.dump(R, open(REP, 'w'), indent=1); print(json.dumps(R, indent=1)[:4000])
