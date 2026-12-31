# DO328JET v0.83c review build (2026-10-19): v0.83b (parking brake v5, quadrant detent text, knob fixes, gust lock bar)
# + cut-off latch on each power lever, single G/A button per knob, barber poles to the CUT OFF tick, red CUT OFF ticks.
# Runs in background Blender on the REVIEW COPY only (C:\dev\do328jet\blender\review\pbq\DO328JET_review_v083c.blend) and saves it.
import bpy, bmesh, json, math, sys, os, time, traceback
from mathutils import Vector, Matrix
T = r"C:\dev\do328jet\blender\tools\ck\pb5"
sys.path.insert(0, T)
import importlib, pbgen, pbv5
importlib.reload(pbgen); importlib.reload(pbv5)
LOG = {'t0': time.time(), 'steps': []}
LP = os.path.join(T, '_v083c_build.json')
AXY, AXZ = 3.49427, 2.32365
RT = [(-45, 0.1058), (41, 0.1058), (45.4, 0.1065), (48.4, 0.1072), (51.3, 0.1082), (54.2, 0.1095), (55.0, 0.1099), (59.2, 0.1125), (62.6, 0.1151), (70, 0.120)]
def Rs(a):
    if a <= RT[0][0]: return RT[0][1]
    for (a0, r0), (a1, r1) in zip(RT, RT[1:]):
        if a0 <= a <= a1: return r0 + (r1 - r0) * (a - a0) / (a1 - a0)
    return RT[-1][1]
def ang_r(w):
    dy, dz = w.y - AXY, w.z - AXZ
    return math.degrees(math.atan2(dy, dz)), math.hypot(dy, dz)
def put(w, a, r):
    return Vector((w.x, AXY + r * math.sin(math.radians(a)), AXZ + r * math.cos(math.radians(a))))
def rot_world(w, d, dx=0.0):
    a, r = ang_r(w); a2 = a + d; r2 = r + (Rs(a2) - Rs(a))
    v = put(w, a2, r2); v.x += dx; return v
def log(*a):
    LOG['steps'].append(' '.join(str(x) for x in a)); json.dump(LOG, open(LP, 'w'), indent=1)

def components(me):
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); bm.verts.ensure_lookup_table()
    seen = set(); comps = []
    for f in bm.faces:
        if f.index in seen: continue
        stack = [f]; fs = []; seen.add(f.index)
        while stack:
            g = stack.pop(); fs.append(g.index)
            for v in g.verts:
                for h in v.link_faces:
                    if h.index not in seen: seen.add(h.index); stack.append(h)
        vs = sorted({v.index for i in fs for v in bm.faces[i].verts})
        comps.append((fs, vs, bm.faces[fs[0]].material_index))
    bm.free(); return comps

try:
    # ---------------- 1. parking brake v5 ----------------
    o = bpy.data.objects['CKPT_PED_PBRAKE']
    P = json.load(open(os.path.join(T, 'P_final.json')))
    V, F, FM, info = pbv5.build_all(P)
    F2 = [list(reversed(f)) if fm in (0, 4) else f for f, fm in zip(F, FM)]     # grip sweep + plate were wound inward
    me = bpy.data.meshes.new('CKPT_PED_PBRAKE_v5')
    me.from_pydata(V, [], F2)
    for m in o.data.materials: me.materials.append(m)          # [M_PedLever, M_PedBoot, M_PedChrome, M_PedPBrake, M_PedYellow]
    mm = {0: 3, 1: 4, 2: 2, 3: 0, 4: 1}
    for p, fm in zip(me.polygons, FM):
        p.material_index = mm[fm]; p.use_smooth = fm in (0, 2)
    me.validate(); me.update()
    old = o.data; o.data = me; me.name = old.name if False else 'CKPT_PED_PBRAKE'
    o['positions'] = 'OFF -17.6 / MAX 6.5 / PARK 17.0 deg'
    o['anim_pts'] = [0, 0, 0, 72, 24.0328, 0, 82, 24.4328, 0.006, 94, 34.5504, 0.006, 100, 34.5504, 0]
    o['clip_keys'] = 'f0 -17.6 deg / f72 6.5 deg / f82 6.9 deg lift 6 mm / f94 17.0 deg lift 6 mm / f100 17.0 deg'
    o['detail'] = ('Parking brake handle v5 (v0.83): polished stem and metal ferrule, dark grey paddle 20 mm thick x 32 mm fore-aft, '
                   'upper third bending outboard into a rounded head (cane-like), five yellow stripes 16 mm wide slanted on the aft face, '
                   'stadium plate with two cross-head screws on the inboard face; fitted on the D-BADA and OY-NCW solved cameras at PARK '
                   '(stripe centroid 16.8 / 17.0 deg), side profile from the left-seat photo and TMJ 76 Fig. 3; OFF forward, MAX stop, '
                   'lift 6 mm into PARK')
    log('pbrake v5', len(me.vertices), len(me.polygons))

    # ---------------- 2. quadrant markings ----------------
    mk = bpy.data.objects['CKPT_PED_Markings']; mw = mk.matrix_world; mwi = mw.inverted(); me = mk.data
    mats = [m.name for m in me.materials]
    iBlue, iRed, iWhite, iLab, iSlot = (mats.index(n) for n in ('M_PedBlue', 'M_PedRed', 'M_PedWhite', 'M_PedLabel', 'M_PedSlot'))
    W = [mw @ v.co for v in me.vertices]
    comps = components(me)
    info_c = []
    for fs, vs, mi in comps:
        xs = [W[i].x for i in vs]; an = [ang_r(W[i])[0] for i in vs]
        info_c.append(dict(fs=fs, vs=vs, mi=mi, x=sum(xs) / len(xs), xmin=min(xs), xmax=max(xs), a=sum(an) / len(an)))
    def side(c):
        if 0.095 <= c['x'] <= 0.135: return 'L'
        if -0.012 <= c['x'] <= 0.030: return 'R'
        return None
    moves = {}      # comp index -> (dangle, dx, scale)
    delete = set(); recolor = {}
    for k, c in enumerate(info_c):
        s = side(c); a = c['a']; mi = c['mi']
        if s and mi == iBlue:
            if abs(a + 29.49) < 0.4: moves[k] = (-2.2, 0, 1)
            elif abs(a + 12.92) < 0.4: moves[k] = (3.72, 0, 1)
            elif abs(a - 41.28) < 0.4: delete.add(k)
        elif s and mi == iLab:
            if -26.5 < a < -23.4: moves[k] = (-2.8, 0, 1)             # TAKE
            elif -22.4 < a < -19.4: moves[k] = (-3.8, 0, 1)           # OFF (take-off)
            elif -9.9 < a < -6.9: moves[k] = (2.5, 0, 1)              # MAX. (climb)
            elif -5.8 < a < -2.8: moves[k] = (2.0, 0, 1)              # CLIMB
            elif 4.1 < a < 7.2: moves[k] = (-1.7, 0, 1)               # MAX. (cruise)
            elif 8.2 < a < 11.2: moves[k] = (-2.0, 0, 1)              # CRUISE
            elif 44.2 < a < 47.4: moves[k] = (-4.2, -0.0092 if s == 'R' else 0.0030, 1)   # IDLE onto its tick row
            elif 57.7 < a < 60.6: moves[k] = (-5.0, -0.0092 if s == 'R' else 0.0030, 1)   # CUT (aligned with IDLE, clear of the knob ends)
            elif 61.3 < a < 64.0: moves[k] = (-5.2, -0.0092 if s == 'R' else 0.0030, 1)   # OFF
        elif s and mi in (iRed, iWhite) and 0.017 <= c['x'] <= 0.022 or (s and mi in (iRed, iWhite) and 0.100 <= c['x'] <= 0.106):
            if 43.5 < a < 56: delete.add(k)                           # old barber pole
        if s and mi == iRed and abs(a - 55.03) < 0.5 and c['xmax'] - c['xmin'] > 0.006: delete.add(k)   # cut-off red ticks
        # POWER letters
        if mi == iLab and (0.040 <= c['x'] <= 0.050 or 0.068 <= c['x'] <= 0.078):
            tgt = {(-21.15): -18.1, (-14.61): -9.2, (-5.70): 0.3, (6.55): 9.1, (22.49): 17.6}
            for a0, a1 in tgt.items():
                if abs(a - a0) < 0.8: moves[k] = (a1 - a, 0, 1.9)
        if mi == iLab and 0.055 <= c['x'] <= 0.066 and 38.5 < a < 41: moves[k] = (-6.3, 0, 1)          # ON
        if mi == iLab and 0.040 <= c['x'] <= 0.080 and 42.5 < a < 45.5 and not (0.040 <= c['x'] <= 0.050 or 0.068 <= c['x'] <= 0.078): moves[k] = (-7.4, 0, 1)   # GUST LOCK
        if mi == iLab and 0.040 <= c['x'] <= 0.080 and 42.5 < a < 45.5 and (0.040 <= c['x'] <= 0.050 or 0.068 <= c['x'] <= 0.078): moves[k] = (-7.4, 0, 1)
        # brake area
        if mi == iLab and -0.087 <= c['x'] <= -0.057 and -9.8 < a < -7.2: moves[k] = (6.0, 0.005, 1)  # ACTIVATED
        if mi == iWhite and abs(c['x'] + 0.0593) < 0.002 and abs(a + 11.14) < 0.5: moves[k] = (6.0, 0.005, 1); recolor[k] = iBlue
        if mi in (iRed, iWhite) and -0.107 <= c['x'] <= -0.095 and -17.8 < a < -1.6: delete.add(k)       # old ACTIVATED wedge
    # GUST LOCK words (8 comps at 43.6-44.5 incl. letters inside the POWER x-columns) handled above
    for k in delete: moves.pop(k, None)
    newco = {}
    for k, (d, dx, sc) in moves.items():
        c = info_c[k]
        if sc != 1:
            cx = c['x']; ca = c['a']
            for i in c['vs']:
                w = W[i]; a, r = ang_r(w)
                a2 = ca + (a - ca) * sc + d; x2 = cx + (w.x - cx) * sc
                r2 = r + (Rs(a2) - Rs(a)); v = put(w, a2, r2); v.x = x2 + dx; newco[i] = v
        else:
            for i in c['vs']: newco[i] = rot_world(W[i], d, dx)
    # slot strip (brake) -> extend aft end to 27 deg
    for k, c in enumerate(info_c):
        if c['mi'] == iSlot and abs(c['x'] + 0.1074) < 0.002:
            for i in c['vs']:
                a, r = ang_r(W[i]); a2 = -19.81 + (a + 19.81) * (27.0 + 19.81) / (18.46 + 19.81)
                newco[i] = put(W[i], a2, r + (Rs(a2) - Rs(a)))
    for i, v in newco.items(): me.vertices[i].co = mwi @ v
    for k, mi in recolor.items():
        for fi in info_c[k]['fs']: me.polygons[fi].material_index = mi
    # delete faces of removed comps, then add new pieces with bmesh
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); bm.verts.ensure_lookup_table()
    kill = [bm.faces[fi] for k in delete for fi in info_c[k]['fs']]
    bmesh.ops.delete(bm, geom=kill, context='FACES')
    def strip(x0, x1, a0, a1, mi, off=0.00005, xt0=None, xt1=None):
        # quad strip on the hump between angles a0..a1, x0..x1 (x0/x1 at a0; xt0/xt1 at a1 for trapezoids), 0.5 deg steps
        n = max(1, int(math.ceil(abs(a1 - a0) / 0.5)))
        xt0 = x0 if xt0 is None else xt0; xt1 = x1 if xt1 is None else xt1
        rowsL = []; rowsR = []
        for j in range(n + 1):
            t = j / n; a = a0 + (a1 - a0) * t; r = Rs(a) + off
            xl = x0 + (xt0 - x0) * t; xr = x1 + (xt1 - x1) * t
            rowsL.append(bm.verts.new(mwi @ put(Vector((xl, 0, 0)), a, r)))
            rowsR.append(bm.verts.new(mwi @ put(Vector((xr, 0, 0)), a, r)))
        for j in range(n):
            f = bm.faces.new((rowsL[j], rowsR[j], rowsR[j + 1], rowsL[j + 1])); f.material_index = mi
        return n
    added = 0
    # new IDLE ticks (blue, 4.6 mm) beside the pole top, on the IDLE text row
    added += strip(0.0100, 0.0146, 41.0, 41.6, iBlue); added += strip(0.1053, 0.1099, 41.0, 41.6, iBlue)
    # barber poles: 7 bands 41.0..55.0 (IDLE tick to CUT OFF tick, sts close-up), 6.4 mm wide against the slot seal
    for (x0, x1) in ((0.0151, 0.0215), (0.0984, 0.1048)):
        for b in range(7):
            a0 = 41.0 + b * (55.0 - 41.0) / 7; a1 = 41.0 + (b + 1) * (55.0 - 41.0) / 7
            added += strip(x0, x1, a0, a1, iRed if b % 2 == 0 else iWhite)
    # red CUT OFF ticks (4.6 mm) beside the pole bottom, mirroring the blue IDLE ticks (D-BADA, sts close-up)
    added += strip(0.0100, 0.0146, 54.7, 55.3, iRed); added += strip(0.1053, 0.1099, 54.7, 55.3, iRed)
    # periods after MAX (climb and cruise lines), both sides
    for (xa, xb) in ((0.0001, 0.0013), (0.1064, 0.1076)):
        added += strip(xa, xb, -5.12, -4.47, iLab); added += strip(xa, xb, 4.68, 5.33, iLab)
    # ACTIVATED wedge: 7 bands -21..-1 deg, 2.5 -> 10 mm wide, centred 6 mm inboard of the old one
    xc = -0.1012 + 0.0067
    for b in range(7):
        a0 = -21.0 + b * 20.0 / 7; a1 = -21.0 + (b + 1) * 20.0 / 7
        w0 = 0.00125 + (0.0050 - 0.00125) * (b / 7); w1 = 0.00125 + (0.0050 - 0.00125) * ((b + 1) / 7)
        added += strip(xc - w0, xc + w0, a0, a1, iRed if b % 2 == 0 else iWhite, xt0=xc - w1, xt1=xc + w1)
    bm.normal_update(); bm.to_mesh(me); bm.free(); me.update()
    log('markings', 'moved comps', len(moves), 'deleted comps', len(delete), 'new quads', added, 'recolor', len(recolor))
    mk['detail'] = mk.get('detail', '') + ' | v0.83: detent rows re-fitted (TMJ 76 photo / D-BADA): CLB tick -9.2, TO tick -31.7, IDLE text on its tick row, CUT OFF 5 deg fwd, 7-band barber poles IDLE tick to CUT OFF tick 41-55 deg with red CUT OFF ticks (v0.83c), MAX. periods, POWER letters 6.5 mm on 8.9 deg pitch, ON GUST LOCK 6-7 deg fwd, ACTIVATED + 7-band wedge 6 deg aft / 5-6 mm inboard, brake slot to 27 deg'

    # ---------------- 3. slot seals ----------------
    ss = bpy.data.objects['CKPT_PED_SlotSurrounds']; mw = ss.matrix_world; mwi = mw.inverted(); me = ss.data
    W = [mw @ v.co for v in me.vertices]
    comps = components(me); gust = ldg = None
    for fs, vs, mi in comps:
        xs = [W[i].x for i in vs]; xm = sum(xs) / len(xs)
        if 0.052 < xm < 0.068: gust = (fs, vs)
        if -0.048 < xm < -0.029: ldg = (fs, vs)
    for i in gust[1]:
        a, r = ang_r(W[i]); a2 = -36.2 + (a + 36.2) * (28.6 + 36.2) / (48.6 + 36.2)
        me.vertices[i].co = mwi @ put(W[i], a2, r + (Rs(a2) - Rs(a)))
    bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
    src = [(fi, [v.index for v in bm.faces[fi].verts], bm.faces[fi].material_index, bm.faces[fi].smooth) for fi in ldg[0]]
    vmap = {}
    for i in ldg[1]:
        w = W[i]; a, r = ang_r(w); a2 = -20.8 + (a + 36.2) * (27.4 + 20.8) / (12.4 + 36.2)
        v = put(w, a2, r + (Rs(a2) - Rs(a))); v.x = -0.1074 + (w.x + 0.0382) * (14.0 / 18.0)
        vmap[i] = bm.verts.new(mwi @ v)
    for fi, vids, mi, sm in src:
        nf = bm.faces.new([vmap[i] for i in vids]); nf.material_index = mi; nf.smooth = sm
    bm.normal_update(); bm.to_mesh(me); bm.free(); me.update()
    HUMP = [(-60, 0.10519), (40, 0.10521), (45, 0.10572), (50, 0.10705), (55, 0.10925), (60, 0.11243), (65, 0.1167), (70, 0.12229), (80, 0.135)]
    def Rh(a):
        if a <= HUMP[0][0]: return HUMP[0][1]
        for (a0, r0), (a1, r1) in zip(HUMP, HUMP[1:]):
            if a0 <= a <= a1: return r0 + (r1 - r0) * (a - a0) / (a1 - a0)
        return HUMP[-1][1]
    mw = ss.matrix_world; mwi = mw.inverted(); nflat = 0
    for v in me.vertices:
        w = mw @ v.co; a, r = ang_r(w); rs = Rh(a)
        if r > rs:
            v.co = mwi @ put(w, a, rs + (r - rs) * 0.4); nflat += 1
    me.update()
    log('seals', 'gust end 28.6', 'brake seal faces', len(ldg[0]), 'flattened verts', nflat)

    # ---------------- 4. power levers ----------------
    # knob targets in WORLD x (outboard end, inboard end); world x = loc.x - local x
    KT = {'L': (0.1073, 0.0667), 'R': (0.0251, 0.0657)}
    for side in ('L', 'R'):
        o = bpy.data.objects['CKPT_PED_PWR_' + side]; me = o.data; lx = o.location.x
        kn = [i for i, m in enumerate(me.materials) if m and m.name in ('M_PedPwrKnob', 'M_PedKnobRing')]
        vs = sorted({v for p in me.polygons if p.material_index in kn for v in p.vertices})
        xs = [me.vertices[i].co.x for i in vs]; x0, x1 = min(xs), max(xs); xc = 0.5 * (x0 + x1)
        tl = sorted((lx - KT[side][0], lx - KT[side][1])); tc = 0.5 * (tl[0] + tl[1]); sx = (tl[1] - tl[0]) / (x1 - x0)
        sd = 0.044 / 0.038; ZC = 0.1752
        for i in vs:
            co = me.vertices[i].co
            co.x = tc + (co.x - xc) * sx; co.y = co.y * sd; co.z = ZC + (co.z - ZC) * sd
        xout = -1 if side == 'L' else 1                     # local direction of the outboard end
        xface = tl[0] if side == 'L' else tl[1]
        tg = bpy.data.objects['CKPT_PED_PWR_%s_TOGA' % side]
        tg.location = Vector((xface + xout * 0.0002, -0.0104, 0.1735))
        # v0.83c: no extra end button (that black stub in the photos is the cut-off latch below the knob) - one G/A button per knob
        # cut-off latch: black U-channel on the outboard face of the blade just below the knob, open aft, brass roller inside,
        # protruding 8 mm (R: ~7.6 mm past the knob end, L: tucked under the knob) - TMJ 76 3.3 / Fig. 3, D-BADA, TMJ Fig. 2 photo, sts close-up
        ln = 'CKPT_PED_PWR_%s_LATCH' % side
        if ln in bpy.data.objects: bpy.data.objects.remove(bpy.data.objects[ln])
        lme = bpy.data.meshes.new(ln)
        bml = bmesh.new(); s_ = xout
        xa = s_ * 0.006; xb = s_ * 0.014; t = 0.0014
        Z0, Z1, Y0, Y1 = 0.136, 0.146, -0.006, 0.006
        def bx(x0, x1, y0, y1, z0, z1, mi):
            x0, x1 = min(x0, x1), max(x0, x1)
            vv = [bml.verts.new((x, y, z)) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
            for q in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
                f = bml.faces.new([vv[i] for i in q]); f.material_index = mi
        bx(xa, xb, Y0, Y1, Z1 - t, Z1, 0)                  # top plate
        bx(xa, xb, Y0, Y1, Z0, Z0 + t, 0)                  # bottom plate
        bx(xa, xb, Y1 - t, Y1, Z0 + t, Z1 - t, 0)          # forward web (channel open aft)
        bx(xb - s_ * t, xb, Y0, Y1 - t, Z0 + t, Z1 - t, 0) # outer end wall
        rc = Vector((0, -0.0012, 0.141)); rr = 0.0022; NS = 16
        def cylx(xs0, xs1, c, r, mi, cap=True):
            r0 = []; r1 = []
            for k in range(NS):
                th = 2 * math.pi * k / NS; d = Vector((0, math.cos(th), math.sin(th))) * r
                r0.append(bml.verts.new(Vector((xs0, c.y, c.z)) + d)); r1.append(bml.verts.new(Vector((xs1, c.y, c.z)) + d))
            for k in range(NS):
                f = bml.faces.new([r0[k], r0[(k + 1) % NS], r1[(k + 1) % NS], r1[k]]); f.material_index = mi; f.smooth = True
            if cap:
                f = bml.faces.new(r0); f.material_index = mi
                f = bml.faces.new(r1); f.material_index = mi
        cylx(xa, xb - s_ * t, rc, rr, 1)                    # brass roller
        cylx(xb, xb + s_ * 0.0006, rc, 0.0011, 2)           # pin head on the outer end wall
        bmesh.ops.recalc_face_normals(bml, faces=bml.faces[:])
        bml.to_mesh(lme); bml.free()
        brass = bpy.data.materials.get('M_PedBrass')
        if brass is None:
            brass = bpy.data.materials['M_PedChrome'].copy(); brass.name = 'M_PedBrass'
            if brass.node_tree:
                for nd in brass.node_tree.nodes:
                    if nd.type == 'BSDF_PRINCIPLED':
                        nd.inputs['Base Color'].default_value = (0.62, 0.45, 0.20, 1.0)
                        if 'Roughness' in nd.inputs: nd.inputs['Roughness'].default_value = 0.35
            brass.diffuse_color = (0.62, 0.45, 0.20, 1.0)
        for m in (bpy.data.materials['M_PedLever'], brass, bpy.data.materials['M_PedChrome']): lme.materials.append(m)
        lo = bpy.data.objects.new(ln, lme)
        for c_ in o.users_collection: c_.objects.link(lo)
        lo.parent = o; lo.matrix_parent_inverse.identity(); lo.location = (0, 0, 0)
        for k_ in ('msfs_node', 'reg_dz', 'cr_dz'):
            if k_ in tg.keys(): lo[k_] = tg[k_]
        lo['kind'] = 'part'
        lo['detail'] = ('Cut-off latch of the %s power lever (TMJ 76 3.3: a latch protects against unintentional engine cut-off when '
                        'pulling back the thrust lever; 76 maintenance: rolls and pins of the power gate): black U-channel 8 x 12 x 10 mm '
                        'on the outboard face of the blade just below the knob, open aft, brass roller and pin - position from TMJ 76 Fig. 3, '
                        'the D-BADA and TMJ Fig. 2 photos and the sts close-up; sizes ESTIMATED; static for now (lift / IDLE-CUT OFF gate '
                        'behaviour belongs to the pinned sim-detent work)' % side)
        LOG.setdefault('latch', []).append([ln, len(lme.vertices), len(lme.polygons)])
        o['anim_pts'] = [0, 13.7729, 0, 11.428571428571429, 0, 0, 62.857142857142854, -40.2077, 0, 74.28571428571429, -50.546, 0, 100, -73.046, 0]
        o['positions'] = 'TAKE OFF / MAX CLIMB / MAX CRUISE / IDLE / CUT OFF = -24.1 / -1.6 / 8.7 / 48.9 / 62.7 deg'
        o['clip_keys'] = 'f0 62.7 deg / f11.4286 48.9 deg / f62.8571 8.7 deg / f74.2857 -1.6 deg / f100 -24.1 deg'
        o['detail'] = o['detail'].split(' | v0.83')[0] + ' | v0.83: knob 41 mm wide x 44 mm dia (D-BADA solved camera 40.6 x 45 mm, TMJ Flight Controls Fig. 54 ratio 1.06), knobs offset inboard to meet in the middle (1 mm gap), one green G/A button on each outboard end, cut-off latch child below each knob (v0.83c), CLB / TO detents re-fitted to the hump ticks (TMJ 76 Fig. 5 lever angles x 1.25 on the hump)'
    log('power levers done')

    # ---------------- 5. gust lock ----------------
    o = bpy.data.objects['CKPT_PED_GUST']; me = o.data
    for v in me.vertices:
        z0 = v.co.z
        if z0 >= 0.139: v.co.x *= 100.0 / 85.0
        if z0 > 0.125: v.co.z = z0 - 0.012
    bm = bmesh.new(); bm.from_mesh(me)
    for sgn in (-1, 1):
        c0 = Vector((sgn * 0.0470, 0, 0.1335)); c1 = Vector((sgn * 0.0560, 0, 0.1335))
        r0 = []; r1 = []
        for k in range(18):
            th = 2 * math.pi * k / 18; d = Vector((0, math.cos(th), math.sin(th))) * 0.006
            r0.append(bm.verts.new(c0 + d)); r1.append(bm.verts.new(c1 + d))
        for k in range(18):
            q = [r0[k], r0[(k + 1) % 18], r1[(k + 1) % 18], r1[k]]
            f = bm.faces.new(q if sgn > 0 else list(reversed(q))); f.material_index = 0; f.smooth = True
        f = bm.faces.new(r1 if sgn > 0 else list(reversed(r1))); f.material_index = 0
        f = bm.faces.new(list(reversed(r0)) if sgn > 0 else r0); f.material_index = 0
    bm.to_mesh(me); bm.free(); me.update()
    o['positions'] = 'OFF -31.9 / ON 24.5 deg'
    o['anim_pts'] = [0, 0, 0, 100, 56.375, 0]
    o['clip_keys'] = 'f0 -31.9 deg / f100 24.5 deg'
    o['detail'] = ('Gust lock lever in the centre slot between the power levers: flat black T-bar 100 mm with round end knobs, GUST / LOCK '
                   'lettering and three yellow bars on top, lying ~2 cm above the hump top at the TAKE OFF row (D-BADA, TMJ 76 Fig. 2 / 3); '
                   'rest = stowed forward (OFF), ON = pulled aft to the end of its slot (slot ends above ON GUST LOCK in TMJ 76 Fig. 2); '
                   'FadecLogic keeps the levers at IDLE while L:DO328_GUST_LOCK = 1 - ON travel from the slot length, INFERRED')
    log('gust lock done')

    bpy.ops.wm.save_mainfile()
    LOG['saved'] = bpy.data.filepath; LOG['ok'] = True
except Exception:
    LOG['ok'] = False; LOG['err'] = traceback.format_exc()[-3000:]
LOG['t'] = round(time.time() - LOG['t0'], 1)
json.dump(LOG, open(LP, 'w'), indent=1)
print('V083_BUILD_DONE', LOG.get('ok'))
