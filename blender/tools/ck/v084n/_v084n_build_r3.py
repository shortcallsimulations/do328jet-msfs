# DO328JET v0.84 model review build N (2026-10-19, after the KCVG-KCLE flight; v084m redone - see FIXES).  Runs in a BACKGROUND Blender on the REVIEW COPY and
# saves that copy (never the main file):
#   1. FGP coupling arrows (squawk #27, the author: 'status indicator lights on the right side of the autopilot panel appears to be floating'):
#      GS_FGP_<AP|YD|CPL>_ArrowR (+ _Lit) 3.2 mm inboard - their tips hung 1.5 mm past the centre section's edge (BL -0.0635).
#   2. overhead paint (#22, 'some of the dashed lines are a different color'): every flat M_OH_Paint* face of the OH_*_Panel meshes turned
#      to the panel's majority orientation (local -Z, as the lettering) - the dash quads were mixed and the sim lights the two sides
#      differently (cream vs white).
#   3. fasteners (#23, 'detail the screws a little bit more and randomize their position similar to the center pedestal' + 'Same with
#      the screws on the reversionary panel'): the overhead Dzus / Phillips / small slotted screws and the pedestal Dzus / small pan heads
#      (not the CDU v4 ones) rebuilt like the CDU's: 32-segment domed head on a thin receptacle ring, the slot (or cross) CUT into the head
#      (exact boolean, slot material on the cut faces), slot angle per fastener from a fixed seed (random but stable).
# FIXES vs v084m: (a) paint turned to face the crew eye (v084m turned it to the panel majority = AWAY from the crew: the lettering was the
# back-facing majority, the dashes faced the crew); (b) fastener axis from the plate face / thinnest direction, signed toward the crew
# (v084m summed the face normals of CLOSED heads = noise -> heads at random angles); (c) flat recessed heads (audio panel Dzus, already
# cup + slot) keep their geometry, only the slot turns to its seeded angle; (d) booleans evaluated in a scratch scene (fast).
# Writes <tools>/v084n/_v084n_build.json.  No os.remove / no sleeps.
import bpy, bmesh, math, json, hashlib, os, sys
from mathutils import Vector, Matrix
T = r"C:\dev\do328jet\blender\tools\ck\v084n"
LOG = {'arrows': {}, 'paint': {}, 'fasteners': {}, 'errors': []}
D = bpy.data
mm = 0.001

# ------------------------------------------------------------------------------------------------ 1. FGP arrows
for nm in ('AP', 'YD', 'CPL'):
    for suf in ('', '_Lit'):
        o = D.objects.get('GS_FGP_%s_ArrowR%s' % (nm, suf))
        if not o: LOG['errors'].append('missing GS_FGP_%s_ArrowR%s' % (nm, suf)); continue
        xs = [(o.matrix_world @ Vector(c)).x for c in o.bound_box]
        mw = o.matrix_world.copy(); mw.translation.x += 0.0032; o.matrix_world = mw
        bpy.context.view_layer.update()
        xs2 = [(o.matrix_world @ Vector(c)).x for c in o.bound_box]
        LOG['arrows'][o.name] = [round(min(xs), 5), round(max(xs), 5), round(min(xs2), 5), round(max(xs2), 5)]

# ------------------------------------------------------------------------------------------------ 2. overhead paint orientation
EYE_MID = Vector((0.0, 4.15, 3.163))
for o in [x for x in D.objects if x.type == 'MESH' and x.name.startswith('OH_') and x.name.endswith('_Panel')]:
    me = o.data; idx = {i for i, m in enumerate(me.materials) if m and m.name.startswith('M_OH_Paint')}
    if not idx: continue
    mw = o.matrix_world; R = mw.to_3x3()
    bm = bmesh.new(); bm.from_mesh(me)
    away = [f for f in bm.faces if f.material_index in idx and (R @ f.normal).dot(EYE_MID - mw @ f.calc_center_median()) < 0]
    tot = sum(1 for f in bm.faces if f.material_index in idx)
    if away:
        bmesh.ops.reverse_faces(bm, faces=away)
        bm.to_mesh(me); me.update()
    LOG['paint'][o.name] = {'flipped_to_crew': len(away), 'paint_faces': tot, 'custom_normals': bool(getattr(me, 'has_custom_normals', False))}
    bm.free()

# ------------------------------------------------------------------------------------------------ 3. fasteners
G = {'bpy': bpy, 'bmesh': bmesh, 'Vector': Vector, 'D': D, 'mm': mm}
exec(open(os.path.join(T, '_v084n_heads.py'), encoding='utf-8').read(), G)
HEAD_MATS, SLOT_MATS, island_list, find_heads = G['HEAD_MATS'], G['SLOT_MATS'], G['island_list'], G['find_heads']
RING_MAT = {'M_OH_Dzus': 'M_OH_Nut', 'M_OH_Screw': None, 'M_PedScrew': 'M_PedGrey', 'M_PedDzus': None, 'M_PedKnob': 'M_PedGrey'}

def seed_angle(key, span):
    h = int(hashlib.md5(key.encode()).hexdigest()[:8], 16)
    return (h % 100000) / 100000.0 * span

def lathe(prof, n, mat):
    """closed solid of revolution about +Z from (rho, z) points (first and last on the axis), n segments -> (V, F, M)"""
    V = []; F = []; M = []
    ring = []
    for k, (r, z) in enumerate(prof):
        if r < 1e-9: V.append((0.0, 0.0, z)); ring.append([len(V) - 1] * n)
        else:
            row = []
            for j in range(n):
                a = 2 * math.pi * j / n; V.append((r * math.cos(a), r * math.sin(a), z)); row.append(len(V) - 1)
            ring.append(row)
    for k in range(len(prof) - 1):
        A, B = ring[k], ring[k + 1]
        for j in range(n):
            j2 = (j + 1) % n
            q = [A[j], A[j2], B[j2], B[j]]
            q2 = []
            for v in q:
                if v not in q2: q2.append(v)
            if len(q2) >= 3: F.append(tuple(q2)); M.append(mat)
    return V, F, M

def box(x0, x1, y0, y1, z0, z1, mat):
    V = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    F = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    return V, F, [mat] * 6

def mk_obj(name, VFM, mats_list):
    V, F, M = VFM
    me = D.meshes.new(name); me.from_pydata([Vector(v) for v in V], [], [list(f) for f in F]); me.update()
    for m in mats_list: me.materials.append(m)
    for p, mi in zip(me.polygons, M): p.material_index = mi
    o = D.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    return o

SCR = D.scenes.new('V084N_SCRATCH')
def cut(head_vfm, cutters, mats_list, name):
    """exact boolean difference of the cutters from the head, evaluated in a scratch scene; returns a new mesh (material indices = mats_list)"""
    h = mk_obj(name + '_h', head_vfm, mats_list); cs = []
    bpy.context.scene.collection.objects.unlink(h); SCR.collection.objects.link(h)
    for k, c in enumerate(cutters):
        co = mk_obj(name + '_c%d' % k, c, mats_list); co.hide_render = True; cs.append(co)
        bpy.context.scene.collection.objects.unlink(co); SCR.collection.objects.link(co)
        md = h.modifiers.new('cut%d' % k, 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.solver = 'EXACT'; md.object = co
        try: md.material_mode = 'INDEX'
        except Exception: pass
    vl = SCR.view_layers[0]; vl.update(); dg = vl.depsgraph; dg.update()      # (the scratch scene's depsgraph exists after update())
    me = D.meshes.new_from_object(h.evaluated_get(dg))
    for o in [h] + cs:
        m = o.data; D.objects.remove(o); D.meshes.remove(m)
    return me

PED_PLATES = {'CKPT_PED_AUDIO_L', 'CKPT_PED_AUDIO_R', 'CKPT_PED_SELECT', 'CKPT_PED_BLANK_C', 'CKPT_PED_BLANK_L', 'CKPT_PED_BLANK_R1',
              'CKPT_PED_BLANK_R2', 'CKPT_PED_BLANK_R3', 'CKPT_PED_BLANK_R4', 'CKPT_PED_ELT', 'CKPT_PED_ENGM_R', 'CKPT_PED_TEST_L',
              'CKPT_PED_TESTAB', 'CKPT_PED_TREND', 'CKPT_PED_TRIM'}          # every plate with fasteners except the CDU (v4 already)
HOWS = {}
TARGETS = [o for o in D.objects if o.type == 'MESH' and ((o.name.startswith('OH_') and o.name.endswith('_Panel')) or o.name in PED_PLATES)]
for o in TARGETS:
    me = o.data; mats = [m.name if m else '' for m in me.materials]
    if not any(m in HEAD_MATS for m in mats): continue
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); bm.verts.ensure_lookup_table()
    heads = find_heads(o, bm, mats)
    for hd in heads: HOWS[hd['how']] = HOWS.get(hd['how'], 0) + 1
    if not heads: bm.free(); continue
    slots = island_list(bm, mats, SLOT_MATS)
    kill = set(); turned = []
    for k, hd in enumerate(heads):
        near = []
        for _, comp in slots:
            cs = sum((f.calc_center_median() for f in comp), Vector()) / len(comp)
            d = cs - hd['base']; up = d.dot(hd['n']); lat = (d - hd['n'] * up).length / mm
            if lat < hd['r'] * 0.9 and -0.3 * mm < up < (hd['h'] + 1.0) * mm and len(comp) <= 12: near.append(comp)
        if hd['h'] < 0.2:
            # flat face of a recessed head (audio panel Dzus: cup + face + slot already): keep it, turn the slot to its seeded angle
            hd['flat'] = True
            a = math.radians(seed_angle('%s#%d' % (o.name, k), 180.0)) - math.radians(45.0)
            vs = list({v for comp in near for f in comp for v in f.verts})
            if vs:
                bmesh.ops.rotate(bm, cent=hd['base'], matrix=Matrix.Rotation(a, 3, hd['n']), verts=vs)
                turned.append({'kind': 'flat_slot_turned', 'r_mm': round(hd['r'], 2), 'deg': round(math.degrees(a), 1), 'mat': hd['mat']})
            continue
        for f in hd['faces']: kill.add(f)
        for comp in near:
            for f in comp: kill.add(f)
    bmesh.ops.delete(bm, geom=list(kill), context='FACES')
    loose = [v for v in bm.verts if not v.link_faces]
    if loose: bmesh.ops.delete(bm, geom=loose, context='VERTS')
    bm.to_mesh(me); me.update(); bm.free()
    # ---- new heads
    def mat_index(name):
        for i, m in enumerate(me.materials):
            if m and m.name == name: return i
        mt = D.materials.get(name)
        if mt is None: return None
        me.materials.append(mt); return len(me.materials) - 1
    lst = list(me.materials)
    add = bmesh.new(); add.from_mesh(me)
    made = []
    xo = Vector((1, 0, 0))
    made.extend(turned)
    for k, hd in enumerate(heads):
        if hd.get('flat'): continue
        n = hd['n']; kind = hd['kind']; key = '%s#%d' % (o.name, k)
        aligned = o.name.startswith('OH_') and kind == 'dzus'
        # v0.84 (the author, overhead photo: 'they're all pointed the same direction'): the overhead Dzus are locked with their slots all
        # athwartships (along BL), +-3 deg; everything else keeps a seeded random angle
        xs = (o.matrix_world.inverted().to_3x3() @ Vector((1, 0, 0))) if aligned else xo
        x = (xs - n * xs.dot(n))
        if x.length < 1e-6: x = Vector((0, 1, 0)) - n * n.y
        x.normalize(); y = n.cross(x)
        ang = math.radians(seed_angle(key, 6.0) - 3.0) if aligned else math.radians(seed_angle(key, 90.0 if kind.startswith('phil') else 180.0))
        xr = x * math.cos(ang) + y * math.sin(ang); yr = n.cross(xr)
        F = Matrix(((xr.x, yr.x, n.x, hd['base'].x), (xr.y, yr.y, n.y, hd['base'].y), (xr.z, yr.z, n.z, hd['base'].z), (0, 0, 0, 1)))
        hi = mat_index(hd['mat']); si = mat_index('M_PedSlot' if o.name.startswith('CKPT') else 'M_OH_Slot')
        rm = RING_MAT.get(hd['mat']); ri = mat_index(rm) if rm else hi
        if ri is None: ri = hi
        lst = list(me.materials)
        R = hd['r'] * mm
        if kind == 'dzus':
            H = (1.6 if o.name.startswith('OH_') else 1.5) * mm
            prof = [(0, 0), (R, 0), (R, 0.42 * mm), (0.96 * R, 0.62 * mm), (0.82 * R, H - 0.42 * mm), (0.55 * R, H - 0.16 * mm), (0.25 * R, H - 0.03 * mm), (0, H)]
            w = (0.95 if R > 3.9 * mm else 0.9) * mm
            cutters = [box(-R - 1 * mm, R + 1 * mm, -w / 2, w / 2, 0.55 * mm, H + 1 * mm, si)]
            ring = lathe([(0, 0.0), (R + 0.9 * mm, 0.0), (R + 0.9 * mm, 0.10 * mm), (R + 0.55 * mm, 0.26 * mm), (R - 0.2 * mm, 0.28 * mm), (0, 0.28 * mm)], 32, ri)
        elif kind == 'slot_s':
            H = 1.0 * mm
            prof = [(0, 0), (R, 0), (R, 0.32 * mm), (0.88 * R, H - 0.3 * mm), (0.5 * R, H - 0.06 * mm), (0, H)]
            cutters = [box(-R - 1 * mm, R + 1 * mm, -0.28 * mm, 0.28 * mm, 0.42 * mm, H + 1 * mm, si)]
            ring = None
        else:   # phil / phil_s: pan head, cross recess (two crossed tapered grooves)
            H = (1.25 if kind == 'phil' else 0.85) * mm * (R / (3.1 * mm) if kind == 'phil' else 1.0)
            prof = [(0, 0), (R, 0), (R, 0.3 * H), (0.9 * R, 0.68 * H), (0.6 * R, 0.94 * H), (0, H)]
            L = 0.62 * R; wd = 0.2 * R; z0 = H - 0.42 * R
            cutters = [box(-L, L, -wd / 2, wd / 2, z0, H + 1 * mm, si), box(-wd / 2, wd / 2, -L, L, z0, H + 1 * mm, si),
                       box(-0.18 * R, 0.18 * R, -0.18 * R, 0.18 * R, z0 - 0.06 * R, H + 1 * mm, si)]
            ring = None
        try:
            emesh = cut(lathe(prof, 32, hi), cutters, lst, 'FST_%s_%d' % (o.name, k))
        except Exception as e:
            LOG['errors'].append('%s %d: %s' % (o.name, k, e)); continue
        emesh.transform(F)
        # sharp edges where the cut meets the dome / at the rim; dome smooth
        bme = bmesh.new(); bme.from_mesh(emesh)
        for f in bme.faces: f.smooth = f.material_index == hi and abs(f.normal.z) < 2
        bme.to_mesh(emesh); bme.free()
        add.from_mesh(emesh)
        D.meshes.remove(emesh)
        if ring:
            rme = D.meshes.new('FSTR'); V, Fc, M = ring
            rme.from_pydata([F @ Vector(v) for v in V], [], [list(f) for f in Fc]); rme.update()
            for m in me.materials: rme.materials.append(m)
            for p, mi in zip(rme.polygons, M): p.material_index = mi; p.use_smooth = True
            add.from_mesh(rme); D.meshes.remove(rme)
        made.append({'aligned': aligned, 'kind': kind, 'r_mm': round(hd['r'], 2), 'deg': round(math.degrees(ang), 1), 'mat': hd['mat']})
    # sharp-edge marking on the new geometry: angle > 35 deg
    add.edges.ensure_lookup_table()
    add.to_mesh(me); me.update(); add.free()
    try:
        if 'sharp_edge' not in me.attributes: me.attributes.new('sharp_edge', 'BOOLEAN', 'EDGE')
        se = me.attributes['sharp_edge'].data
        bmz = bmesh.new(); bmz.from_mesh(me); bmz.edges.ensure_lookup_table()
        for e in bmz.edges:
            if len(e.link_faces) == 2 and e.link_faces[0].normal.angle(e.link_faces[1].normal, 0) > math.radians(35): se[e.index].value = True
        bmz.free()
    except Exception as ex:
        LOG['errors'].append('sharp %s: %s' % (o.name, ex))
    LOG['fasteners'][o.name] = made

LOG['n_fasteners'] = sum(len(v) for v in LOG['fasteners'].values())

# ------------------------------------------------------------------------------------------------ 4. T/O CONF test button live
# (the author after landing: 'Oh also TO config test is currently inop'): the pedestal ELT-row button CKPT_PED_ELT_TEST_TO_CONF becomes an
# export node with a press clip like the stall-test buttons (make_cfg: hold = L:DO328_TOCONF_TEST 1; CasLogic: simulated take-off power)
o = D.objects.get('CKPT_PED_ELT_TEST_TO_CONF'); ref = D.objects.get('CKPT_PED_ELT_TEST_LH_STALL')
if o and ref:
    o['msfs_node'] = 1; o['anim_clip'] = 'ped_toconf_test'; o['anim_kind'] = ref['anim_kind']; o['anim_keys'] = list(ref['anim_keys'])
    LOG['toconf'] = {k: (list(o[k]) if k == 'anim_keys' else o[k]) for k in ('msfs_node', 'anim_clip', 'anim_kind', 'anim_keys')}
else:
    LOG['errors'].append('T/O CONF button or reference missing')
os.makedirs(T, exist_ok=True)
LOG['how'] = HOWS
json.dump(LOG, open(os.path.join(T, '_v084n_build.json'), 'w'), indent=1)
bpy.ops.wm.save_mainfile()
print('V084N_BUILD_DONE', LOG['n_fasteners'], len(LOG['errors']))
