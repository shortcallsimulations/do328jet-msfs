# DO328JET LTX plan orientation fix (set CAP review r1, 2026-10-22): most overhead cap legends (M_OH_Leg* / M_OH_Lit* on OH_* caps) were
# modelled with their face normals pointing INTO the cap (they sit 0.1 / 0.2 mm in front of the M_OH_Lens face; the exporter writes open
# meshes double-sided, so the sim never showed it).  ltx_build3.py takes the quad normal from the source faces and offsets the quad by
# lift_mm along it -> those quads landed inside the cap body and the lift pushed them further in (review r1: no overhead legends at all).
# For every plan quad: back off lift_mm to the source plane, ray-cast both ways (skipping the legend source faces themselves) against the
# scene; the nearest real surface must be BEHIND the quad.  If it is in front, the quad is flipped: corner + uv order reversed (winding;
# the position -> uv mapping is unchanged, so no mirroring), normal negated, corners moved to source plane + lift_mm on the outside.
# Read-only on the blend.  Run on the main file (original source faces):
#   blender -b <main.blend> --factory-startup --python _ltx_orient.py -- <plan_in.json> <plan_out.json>
# or live: ARGS = [plan_in, plan_out]; exec(open(this).read())
import bpy, sys, json, hashlib, traceback
from mathutils import Vector
try: A = ARGS
except NameError: A = sys.argv[sys.argv.index('--') + 1:]
PIN, POUT = A[0], A[1]
SRC = {'M_OH_LegW', 'M_OH_LegA', 'M_OH_LegG', 'M_OH_LegR', 'M_OH_LegB', 'M_OH_LitW', 'M_OH_LitA', 'M_OH_LitG', 'M_OH_LitR', 'M_OH_LitB',
       'M_OH_FireLeg'}
LIM = 0.004
R = {'plan_in': PIN, 'ok': [], 'flipped': [], 'ambiguous': []}
try:
    D = bpy.data; sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get()
    raw = open(PIN, 'rb').read(); R['plan_in_md5'] = hashlib.md5(raw).hexdigest(); P = json.loads(raw)
    LIFT = P['lift_mm'] / 1000.0
    def hitmat(ob, idx):
        e = ob.evaluated_get(dg).data
        if idx >= len(e.polygons): return None
        mi = e.polygons[idx].material_index
        return e.materials[mi].name if mi < len(e.materials) and e.materials[mi] else None
    def cast(c, d):
        o = c.copy()
        for _ in range(16):
            hit, loc, nor, idx, ob, _m = sc.ray_cast(dg, o + d * 2e-6, d, distance=LIM)
            if not hit or (loc - c).length > LIM: return None, None
            mn = hitmat(ob, idx)
            if mn in SRC: o = loc; continue
            return (loc - c).length, '%s:%s' % (ob.name, mn)
        return None, None
    for on, v in P['objects'].items():
        ob = D.objects.get(on)
        if ob is None: R['ambiguous'].append([on, -1, 'object missing']); continue
        M = ob.matrix_world; R3 = M.to_3x3()
        for qi, q in enumerate(v.get('quads', [])):
            n = Vector(q['normal']).normalized()
            pl = sum((Vector(c) for c in q['corners']), Vector()) / len(q['corners']) - n * LIFT
            cw = M @ pl; nw = (R3 @ n).normalized()
            dp, hp = cast(cw, nw); dm, hm = cast(cw, -nw)
            rec = [on, qi, None if dp is None else round(dp * 1000, 3), hp, None if dm is None else round(dm * 1000, 3), hm]
            if dm is not None and (dp is None or dm < dp): R['ok'].append(rec)
            elif dp is not None and (dm is None or dp < dm):
                q['corners'] = [list(Vector(c) - n * (2 * LIFT)) for c in reversed(q['corners'])]
                q['uv'] = list(reversed(q['uv'])); q['normal'] = list(-n); q['orient_fix'] = 'flipped (source normals pointed into the surface)'
                R['flipped'].append(rec)
            else: R['ambiguous'].append(rec)
    P['orient'] = {'flipped': len(R['flipped']), 'ok': len(R['ok']), 'ambiguous': len(R['ambiguous']), 'from': R['plan_in_md5']}
    with open(POUT, 'w', newline='') as f: json.dump(P, f, indent=1)
    R['plan_out_md5'] = hashlib.md5(open(POUT, 'rb').read()).hexdigest()
    R['n'] = {k: len(R[k]) for k in ('ok', 'flipped', 'ambiguous')}; R['done'] = not R['ambiguous']
except Exception:
    R['done'] = False; R['err'] = traceback.format_exc()[-3000:]
with open(POUT + '.orient.json', 'w', newline='') as f: json.dump(R, f, indent=0)
print('LTX_ORIENT_DONE', R.get('done'), R.get('n'), R.get('err', '')[-300:])
