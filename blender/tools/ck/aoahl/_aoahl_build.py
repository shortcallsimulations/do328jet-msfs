# DO328JET AOA vanes + LH Type III hatch motion (2026-10-25; the author: "Is there anything you'd like to work on ... AOA vanes + exit hatch"
# -> review renders only, nothing swapped into the main file).
#   blender -b <main.blend> --python _aoahl_build.py -- <out.blend> <result.json> [sections]
#   sections (comma list, default all): aoa, solve, hatchL  (+ whatif, l08shift: review options)
#   aoa     PROBE_AOA_L / _R: free vanes, clip aoa_l / aoa_r 0-100 = vane angle -40 .. +40 deg about the local Z (skin normal), 50 = 0 deg
#           (the modelled pose); +angle = the vane tail rises (flow from below = positive angle of attack).  Rotation mode -> ZYX so the
#           Z channel turns about the local axis (orientation unchanged).  Keys every 5 frames, linear.
#   solve   both Type III hatches: door_anim.py 'typeiii' motion (tilt about the trim's inner bottom edge 12-40, lift 30 mm 40-55 when the
#           pull is >= 0.15, pull in 55-80, removed 82-100) solved again for the largest pull, then the largest tilt, with the hatch AND all
#           its children (trim, glass, handle, placards) against everything in the cabin near the exit (seats, bins, PSUs, placards,
#           shades, bezels, grilles, signs: no contact allowed) and the lining / sidewall panels / frames (no more contacts than closed).
#           Report only.  RH = check of the method (door_anim solved 12 deg / 0.45 m against the seats in v1).
#   hatchL  re-bakes hatch_typeiii_l with the solved LH values (action hatch_typeiii_l_HATCH_TypeIII_L, frames 0-100 every 2).
import bpy, math, json, sys, time, traceback, hashlib, os
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
A_ = sys.argv[sys.argv.index('--') + 1:]; OUT, RES = A_[0], A_[1]
SECTIONS = A_[2].split(',') if len(A_) > 2 else ['aoa', 'solve', 'hatchL']
SCR = r"C:\dev\do328jet\blender"; R = {'sections': SECTIONS, 'checks': {}, 'err': None, 't0': time.strftime('%H:%M:%S')}
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
def save_res(): json.dump(R, open(RES, 'w'), indent=1)
try:
    R['base_md5'] = md5(bpy.data.filepath)
    CG = {}; exec(open(SCR + r"\cabin_geom.py", encoding="utf-8").read(), CG); LIN = CG['liner_inset']
    D = bpy.data; scn = bpy.context.scene; vl = bpy.context.view_layer; scn.frame_set(0); vl.update(); CK = R['checks']
    def cl(t): return min(max(t, 0.0), 1.0)
    def ss(t): t = cl(t); return t * t * (3 - 2 * t)
    def rp(f, a, b): return ss((f - a) / (b - a))
    def tree(o, M=None):
        dg = bpy.context.evaluated_depsgraph_get(); oe = o.evaluated_get(dg); me = oe.to_mesh(); M = M or o.matrix_world
        t = BVHTree.FromPolygons([M @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons]); oe.to_mesh_clear(); return t
    def local_mesh(o, M):
        dg = bpy.context.evaluated_depsgraph_get(); oe = o.evaluated_get(dg); me = oe.to_mesh()
        V = [M @ v.co for v in me.vertices]; F = [tuple(p.vertices) for p in me.polygons]; oe.to_mesh_clear(); return V, F
    def bbox(o):
        bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
        return Vector((min(v.x for v in bb), min(v.y for v in bb), min(v.z for v in bb))), Vector((max(v.x for v in bb), max(v.y for v in bb), max(v.z for v in bb)))
    def descendants(o):
        out = []
        for c in o.children: out.append(c); out += descendants(c)
        return out
    pref = bpy.context.preferences.edit; interp0 = pref.keyframe_new_interpolation_type

    # ===================================================================================== aoa
    if 'aoa' in SECTIONS:
        pref.keyframe_new_interpolation_type = 'LINEAR'
        RNG = 40.0; out = {}
        for sd, nm in (('l', 'PROBE_AOA_L'), ('r', 'PROBE_AOA_R')):
            o = D.objects[nm]; M0 = o.matrix_world.copy()
            if o.animation_data: o.animation_data_clear()
            Mb = o.matrix_basis.copy(); o.rotation_mode = 'ZYX'; o.rotation_euler = Mb.to_euler('ZYX'); vl.update(); z0 = o.rotation_euler.z
            dM = max(abs(a - b) for ra, rb in zip(o.matrix_world, M0) for a, b in zip(ra, rb))
            def tail(dz):
                e = o.rotation_euler.copy(); e.z = z0 + dz; return e.to_matrix() @ Vector((1, 0, 0))
            s = 1 if tail(0.05).z > tail(0.0).z else -1
            for f in range(0, 101, 5):
                o.rotation_euler.z = z0 + s * math.radians((f - 50) / 50 * RNG); o.keyframe_insert('rotation_euler', frame=f)
            a = o.animation_data.action; anim = 'aoa_' + sd; nmA = anim + '_' + nm
            old = D.actions.get(nmA)
            if old and old != a: D.actions.remove(old)
            a.name = nmA; o['anim'] = anim
            o['anim_note'] = ("%s 0-100 = vane angle -40 .. +40 deg about the local Z (skin normal), 50 = 0 deg (the modelled pose), + = tail up "
                              "(flow from below = positive AoA). Free vane: XML drives it from the local flow angle (INCIDENCE ALPHA x upwash, "
                              "parked at low airspeed)" % anim)
            scn.frame_set(50); vl.update(); d50 = max(abs(a_ - b_) for ra, rb in zip(o.matrix_world, M0) for a_, b_ in zip(ra, rb))
            ends = {}
            for f in (0, 100):
                scn.frame_set(f); vl.update(); t = o.matrix_world.to_3x3() @ Vector((1, 0, 0)); ends[str(f)] = [round(v, 3) for v in t]
            scn.frame_set(0); vl.update()
            # vane against the nose skin / anything near at the end stops
            mn, mx = bbox(o); near = []
            for q in D.objects:
                if q.type != 'MESH' or q == o or q.hide_render: continue
                a2, b2 = bbox(q)
                if b2.x < mn.x - 0.15 or a2.x > mx.x + 0.15 or b2.y < mn.y - 0.15 or a2.y > mx.y + 0.15 or b2.z < mn.z - 0.15 or a2.z > mx.z + 0.15: continue
                near.append(q)
            hits = {}
            for f in (50, 0, 25, 75, 100):
                scn.frame_set(f); vl.update(); tv = tree(o)
                for q in near:
                    k = len(tv.overlap(tree(q)))
                    if k: hits.setdefault(q.name, {})[str(f)] = k
            scn.frame_set(0); vl.update()
            out[nm] = {'sign': s, 'zyx_matrix_change': dM, 'frame50_vs_model': d50, 'tail_dir_f0_f100': ends, 'near': [q.name for q in near][:12], 'contacts': hits}
        CK['aoa'] = out; pref.keyframe_new_interpolation_type = interp0; save_res()

    # ===================================================================================== review option: L08 aft
    # what-if (r2): with CAB_Seat_L08 4 cm aft the LH hatch clears with the RH motion (12 deg / 0.45 m); L08 -> L09 pitch 0.789 -> 0.749 m.
    if 'l08shift' in SECTIONS:
        DY = 0.04; moved = []
        for n in ('CAB_Seat_L08', 'CAB_Seat_L08_ArmBox'):
            o = D.objects.get(n)
            if o is None: continue
            o.matrix_world = Matrix.Translation(Vector((0, DY, 0))) @ o.matrix_world; moved.append(n)
        vl.update(); CK['l08shift'] = {'dy': DY, 'moved': moved}; save_res()

    # ===================================================================================== Type III solve
    def typeiii_setup(name, side):
        h = D.objects[name]; sx = 1 if side == 'L' else -1
        scn.frame_set(0); vl.update(); O = h.matrix_world.translation.copy(); zb = 2.694 - 0.485
        hb = tree(h); r = hb.ray_cast(Vector((sx * 3.0, O.y, zb + 0.012)), Vector((-sx, 0, 0)), 4.0)
        xb = r[0].x if r[0] is not None else O.x
        B = Vector((xb - sx * LIN(zb), O.y, zb))
        Hi = h.matrix_world.inverted(); parts = [local_mesh(h, Matrix.Identity(4))] + [local_mesh(d, Hi @ d.matrix_world) for d in descendants(h) if d.type == 'MESH']
        def pose(f, pull, tilt):
            a = tilt * rp(f, 12, 40); phi = -sx * a; Rm = Matrix.Rotation(phi, 3, 'Y'); lift = 0.030 if pull >= 0.15 else 0.0
            org = B + Rm @ (O - B) + Vector((-sx * 0.008 * rp(f, 4, 12), 0, 0)) + Vector((0, 0, lift * rp(f, 40, 55))) + Vector((-sx * pull * rp(f, 55, 80), 0, 0))
            return org, phi
        def wtree(f, pull, tilt):
            org, phi = pose(f, pull, tilt); M = Matrix.Translation(org) @ Matrix.Rotation(phi, 4, 'Y'); V = []; F = []
            for (Vl, Fl) in parts:
                off = len(V); V += [M @ v for v in Vl]; F += [tuple(off + i for i in fc) for fc in Fl]
            return BVHTree.FromPolygons(V, F)
        fam = {h.name} | {d.name for d in descendants(h)}
        STRUCT = ('CAB_Liner', 'CAB_Frames', 'CAB_SidewallPanels_L', 'CAB_SidewallPanels_R')
        furn = {}; struct = {}
        for q in D.objects:
            if q.type != 'MESH' or q.name in fam or q.hide_render: continue
            if q.name.startswith(('CUT', 'BAKE_', 'REF_')) or 'Lit' in q.name or 'Click' in q.name or q.name.startswith('INT_EnvOccluder'): continue
            if not any(c.name.startswith('INT_') for c in q.users_collection): continue
            a2, b2 = bbox(q)
            if sx > 0 and (b2.x < 0.30 or a2.x > 1.30): continue
            if sx < 0 and (a2.x > -0.30 or b2.x < -1.30): continue
            if b2.y < O.y - 0.80 or a2.y > O.y + 0.80 or b2.z < 1.80 or a2.z > 3.50: continue
            (struct if q.name in STRUCT else furn)[q.name] = tree(q)
        base = {n: len(wtree(0, 0.0, 0.0).overlap(t)) for n, t in struct.items()}
        return dict(h=h, sx=sx, O=O, B=B, pose=pose, wtree=wtree, furn=furn, struct=struct, base=base)
    def clashes(S, pull, tilt, frames, first=False):
        hit = {}
        for f in frames:
            wt = S['wtree'](f, pull, tilt)
            for n, t in S['furn'].items():
                k = len(wt.overlap(t))
                if k:
                    hit.setdefault(n, []).append((f, k))
                    if first: return hit
            for n, t in S['struct'].items():
                k = len(wt.overlap(t))
                if k > S['base'][n]:
                    hit.setdefault(n, []).append((f, k))
                    if first: return hit
        return hit
    def solve(S):
        for pull in [0.45 - 0.025 * k for k in range(18)] + [0.01, 0.0]:
            for td in (12.0, 10.0, 8.0, 6.0, 4.0, 2.0, 0.0):
                if not clashes(S, pull, math.radians(td), range(80, 11, -4), first=True): return pull, td, True
        return 0.0, 0.0, False
    SOL = {}
    if 'solve' in SECTIONS or 'hatchL' in SECTIONS:
        for nm, sd in (('HATCH_TypeIII_L', 'L'), ('HATCH_TypeIII_R', 'R')):
            if 'solve' not in SECTIONS and sd == 'R': continue
            S = typeiii_setup(nm, sd); pull, td, ok = solve(S); SOL[nm] = (S, pull, td, ok)
            h = S['h']
            CK['solve_' + sd] = {'pull': round(pull, 3), 'tilt_deg': td, 'ok': ok, 'current': {'pull': h.get('anim_pull'), 'tilt_deg': h.get('anim_tilt_deg')},
                                 'pivot_B': [round(v, 4) for v in S['B']], 'furniture': sorted(S['furn']), 'structure_closed_contacts': S['base'],
                                 'clash_at_solution': clashes(S, pull, math.radians(td), range(0, 81, 4)),
                                 'what_stops_more': {('pull %.3f tilt 12' % min(0.45, pull + 0.025)): clashes(S, min(0.45, pull + 0.025), math.radians(12.0), range(80, 11, -4), first=True),
                                                     ('pull %.3f tilt %d' % (pull, min(12, td + 2))): clashes(S, pull, math.radians(min(12.0, td + 2)), range(80, 11, -4), first=True)}}
            save_res()

    # ===================================================================================== what-if (LH): frames ignored / L08 moved aft
    if 'whatif' in SECTIONS:
        S = typeiii_setup('HATCH_TypeIII_L', 'L'); wi = {}
        fr = S['struct'].pop('CAB_Frames', None)
        p_, t_, ok_ = solve(S); wi['no_frames'] = {'pull': round(p_, 3), 'tilt_deg': t_, 'ok': ok_}
        s8 = D.objects['CAB_Seat_L08']; a8 = D.objects.get('CAB_Seat_L08_ArmBox')
        for d in (0.04, 0.06, 0.08, 0.10):
            Mt = Matrix.Translation(Vector((0, d, 0)))
            S['furn']['CAB_Seat_L08'] = tree(s8, Mt @ s8.matrix_world)
            if a8: S['furn']['CAB_Seat_L08_ArmBox'] = tree(a8, Mt @ a8.matrix_world)
            p_, t_, ok_ = solve(S)
            wi['L08_aft_%.2f_no_frames' % d] = {'pull': round(p_, 3), 'tilt_deg': t_, 'ok': ok_,
                                               'stops_more': clashes(S, min(0.45, p_ + 0.025), math.radians(12.0), range(80, 11, -4), first=True)}
            if fr is not None:
                S['struct']['CAB_Frames'] = fr; p2, t2, ok2 = solve(S); S['struct'].pop('CAB_Frames')
                wi['L08_aft_%.2f_with_frames' % d] = {'pull': round(p2, 3), 'tilt_deg': t2, 'ok': ok2}
        # L09 clearance if L08 moves aft (seat back of L08 vs L09 cushion: current gap)
        s9 = D.objects['CAB_Seat_L09']; b8 = bbox(s8); b9 = bbox(s9)
        wi['L08_L09_y'] = {'L08': [round(b8[0].y, 3), round(b8[1].y, 3)], 'L09': [round(b9[0].y, 3), round(b9[1].y, 3)]}
        CK['whatif_L'] = wi; save_res()

    # ===================================================================================== re-bake LH
    if 'hatchL' in SECTIONS:
        S, pull, td, ok = SOL['HATCH_TypeIII_L']; h = S['h']
        if not ok: raise RuntimeError('LH hatch solve found no clear motion')
        if h.animation_data: h.animation_data_clear()
        h.rotation_mode = 'XYZ'; h.rotation_euler = (0, 0, 0); h.scale = (1, 1, 1); tilt = math.radians(td)
        pref.keyframe_new_interpolation_type = 'BEZIER'
        for f in range(0, 101, 2):
            org, phi = S['pose'](min(f, 80), pull, tilt)
            h.location = org; h.rotation_euler = (0.0, phi, 0.0); h.scale = (1, 1, 1) if f <= 80 else (0, 0, 0)
            for p_ in ('location', 'rotation_euler', 'scale'): h.keyframe_insert(p_, frame=f)
        pref.keyframe_new_interpolation_type = interp0
        h.scale = (1, 1, 1); a = h.animation_data.action; nmA = 'hatch_typeiii_l_HATCH_TypeIII_L'
        old = D.actions.get(nmA)
        if old and old != a: D.actions.remove(old)
        a.name = nmA; h['anim'] = 'hatch_typeiii_l'; h['anim_pull'] = round(pull, 3); h['anim_tilt_deg'] = td
        h['anim_note'] = ("hatch_typeiii_l 0-100: 4-12 handle pulled (hatch off its seal 8 mm), 12-40 top tilts %d deg into the cabin about the inner "
                          "bottom edge, 40-55 lifted %s, 55-80 pulled %.2f m into the cabin (largest clear of the seats, bins, PSUs and lining - "
                          "tools/ck/aoahl, 2026-10-25), 82-100 removed (scale 0). FCOM sequence; film EmExiOpe" % (td, '30 mm' if pull >= 0.15 else '0 (pull < 0.15)', pull))
        scn.frame_set(0); vl.update()
        CK['hatchL_baked'] = {'pull': round(pull, 3), 'tilt_deg': td, 'frames': len(range(0, 101, 2))}
        save_res()
    bpy.ops.wm.save_as_mainfile(filepath=OUT, copy=True, compress=True)
    R['out_md5'] = md5(OUT); R['ok'] = True
except Exception:
    R['err'] = traceback.format_exc()[-4000:]; R['ok'] = False
R['t1'] = time.strftime('%H:%M:%S'); save_res()
print('AOAHL_DONE', R.get('ok'))
