# DO328JET v0.83d review build (2026-10-19): v0.83b (parking brake v5, quadrant detent text, knob fixes, gust lock bar)
# + v0.83c (cut-off latch, single G/A button per knob, barber poles to the CUT OFF tick, red CUT OFF ticks)
# + v0.83d/e (latch 5 mm lower, parking brake track rebuilt, flap gate v2 + taller flap handle)
# + v0.83f (the author 2026-10-19: G/A button up on the arm centreline, cylindrical latch, brake grip tip curls inboard, flap gate top block -> sloped face)
# + v0.83g (G/A bezel moved with the button; power-lever detents onto their hump ticks; gust-lock bar stowed further fwd + 4.5 mm lower, slot extended).
# Runs in background Blender on the REVIEW COPY only (C:\dev\do328jet\blender\review\pbq\DO328JET_review_v083g.blend) and saves it.
import bpy, bmesh, json, math, sys, os, time, traceback
from mathutils import Vector, Matrix
T = r"C:\dev\do328jet\blender\tools\ck\pb5"
sys.path.insert(0, T)
import importlib, pbgen, pbv5
importlib.reload(pbgen); importlib.reload(pbv5)
LOG = {'t0': time.time(), 'steps': []}
LP = os.path.join(T, '_v083g_build.json')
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
    P = json.load(open(os.path.join(T, 'P_v083f.json')))          # v0.83f: grip tip curls back inboard (TMJ Flight Controls Fig. 54, the author)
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
        a, r = ang_r(W[i]); a2 = -39.4 + (a + 36.2) * (28.6 + 39.4) / (48.6 + 36.2)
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
    log('seals', 'gust slot -39.4..28.6', 'brake seal faces', len(ldg[0]), 'flattened verts', nflat)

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
        tg.location = Vector((xface + xout * 0.0002, 0.0, ZC + 0.0055))      # v0.83f: on the blade centreline, 5.5 mm above the knob axis (Fig. 54 / Fig. 3, the author)
        oldc = Vector((0.0, -0.009 * sd, ZC + (0.1737 - ZC) * sd)); newc = Vector((0.0, 0.0, ZC + 0.0055)); nb = 0
        for v in me.vertices:                                            # v0.83g: the G/A bezel ring on the knob end face moves with the button
            co = v.co
            if abs(co.x - xface) < 0.004 and math.hypot(co.y - oldc.y, co.z - oldc.z) < 0.009:
                co.y += newc.y - oldc.y; co.z += newc.z - oldc.z; nb += 1
        me.update(); LOG.setdefault('toga_bezel_verts', []).append([side, nb])
        tg['detail'] = ('G/A (go-around) button on the outboard end of the %s power-lever knob, on the blade centreline 5.5 mm above the knob axis '
                        '(TMJ Flight Controls Fig. 54, TMJ 76 Fig. 3, the author) - 9.2 mm cap, push 1.5 mm; colour from TMJ 76 Fig. 2 photo' % side)
        # v0.83c: no extra end button (that black stub in the photos is the cut-off latch below the knob) - one G/A button per knob
        # cut-off latch: black U-channel on the outboard face of the blade just below the knob, open aft, brass roller inside,
        # protruding 8 mm (R: ~7.6 mm past the knob end, L: tucked under the knob) - TMJ 76 3.3 / Fig. 3, D-BADA, TMJ Fig. 2 photo, sts close-up
        ln = 'CKPT_PED_PWR_%s_LATCH' % side
        if ln in bpy.data.objects: bpy.data.objects.remove(bpy.data.objects[ln])
        lme = bpy.data.meshes.new(ln)
        bml = bmesh.new(); s_ = xout
        # v0.83f: cylinder (the author; TMJ Flight Controls Fig. 54 / TMJ 76 Fig. 3 stubs): 12 mm dia, 14 mm out of the blade face, centre 27 mm
        # below the knob (Fig. 54 proportions), chamfered outer edge, brass end face
        xa = s_ * 0.006; xb = s_ * 0.020; LC = Vector((0, 0.0, 0.126)); NS = 24
        def ringx(x, r):
            return [bml.verts.new(Vector((x, LC.y + r * math.cos(2 * math.pi * k / NS), LC.z + r * math.sin(2 * math.pi * k / NS)))) for k in range(NS)]
        def band(a, b, mi, sm=True):
            for k in range(NS):
                f = bml.faces.new([a[k], a[(k + 1) % NS], b[(k + 1) % NS], b[k]]); f.material_index = mi; f.smooth = sm
        R0 = ringx(xa - s_ * 0.0005, 0.0060); R1 = ringx(xb - s_ * 0.0010, 0.0060); R2 = ringx(xb, 0.0050)
        R3 = ringx(xb, 0.0042); R4 = ringx(xb + s_ * 0.0004, 0.0042)
        band(R0, R1, 0); band(R1, R2, 0); band(R2, R3, 0, False); band(R3, R4, 1)
        f = bml.faces.new(R4); f.material_index = 1
        f = bml.faces.new(R0); f.material_index = 0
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
                        'pulling back the thrust lever; 76 maintenance: rolls and pins of the power gate): black cylinder 12 mm dia sticking '
                        '14 mm out of the outboard face of the blade, centre 27 mm below the knob, chamfered, brass end face - shape and position '
                        'from TMJ Flight Controls Fig. 54 and TMJ 76 Fig. 3 (the author), D-BADA / TMJ Fig. 2 photos and the sim close-up; sizes ESTIMATED; static for now (lift / IDLE-CUT OFF gate '
                        'behaviour belongs to the pinned sim-detent work)' % side)
        LOG.setdefault('latch', []).append([ln, len(lme.vertices), len(lme.polygons)])
        # v0.83g: detents onto their hump ticks (D-BADA parked levers + sim close-up: CUT OFF tick 55.0); TO 0.9 deg short of its tick so the
        # stowed gust-lock bar (-37.0) clears the blades / latches by ~3.5 mm (bar can't go further fwd without hitting the select-panel knobs)
        o.rotation_euler.x = math.radians(41.3)
        o['anim_pts'] = [0, 13.7, 0, 11.428571428571429, 0, 0, 62.857142857142854, -40.2, 0, 74.28571428571429, -50.5, 0, 100, -72.1, 0]
        o['positions'] = 'TAKE OFF / MAX CLIMB / MAX CRUISE / IDLE / CUT OFF = -30.8 / -9.2 / 1.1 / 41.3 / 55.0 deg'
        o['clip_keys'] = 'f0 55.0 deg / f11.4286 41.3 deg / f62.8571 1.1 deg / f74.2857 -9.2 deg / f100 -30.8 deg'
        o['rest'] = '41.3 deg'
        o['detail'] = o['detail'].split(' | v0.83')[0] + ' | v0.83: knob 41 mm wide x 44 mm dia (D-BADA solved camera 40.6 x 45 mm, TMJ Flight Controls Fig. 54 ratio 1.06), knobs offset inboard to meet in the middle (1 mm gap), one green G/A button on each outboard end on the blade centreline above the knob axis (v0.83f), cylindrical cut-off latch child below each knob (v0.83c/f), detents on the hump ticks (v0.83g): CUT OFF 55.0 / IDLE 41.3 / MCR 1.1 / MCL -9.2 / TO -30.8 (0.9 deg short of its tick for gust-lock bar clearance)'
    log('power levers done')

    # ---------------- 5. gust lock ----------------
    o = bpy.data.objects['CKPT_PED_GUST']; me = o.data
    for v in me.vertices:
        z0 = v.co.z
        if z0 >= 0.139: v.co.x *= 100.0 / 85.0
        if z0 > 0.125: v.co.z = z0 - 0.0165                             # v0.83g: 4.5 mm lower than v0.83 so it tucks under the select-panel knobs
    bm = bmesh.new(); bm.from_mesh(me)
    for sgn in (-1, 1):
        c0 = Vector((sgn * 0.0470, 0, 0.1290)); c1 = Vector((sgn * 0.0560, 0, 0.1290))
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
    o.rotation_euler.x = math.radians(-37.0)
    o['positions'] = 'OFF -37.0 / ON 24.5 deg'
    o['rest'] = '-37.0 deg'
    o['anim_pts'] = [0, 0, 0, 100, 61.5, 0]
    o['clip_keys'] = 'f0 -37.0 deg / f100 24.5 deg'
    o['detail'] = ('Gust lock lever in the centre slot between the power levers: flat black T-bar 100 mm with round end knobs, GUST / LOCK '
                   'lettering and three yellow bars on top, stowed fully forward at -37.0 deg tucked under the select-panel knobs (left-seat photo, the author), ~1.5 cm above the hump; '
                   'clears the blades / latches at TO -30.8 by ~3.5 mm and the select knobs / blank panel by ~1 mm (world-space check); '
                   'rest = stowed forward (OFF), ON = pulled aft to the end of its slot (slot ends above ON GUST LOCK in TMJ 76 Fig. 2); '
                   'FadecLogic keeps the levers at IDLE while L:DO328_GUST_LOCK = 1 - ON travel from the slot length, INFERRED')
    log('gust lock done')

    # ---------------- 6. parking brake track (v0.83d) ----------------
    # sim close-up + OY-NCW: open dark channel, thick black rubber lip along its LH edge, thin lip on the RH edge,
    # red end piece where the track runs into the raised top block of the flap gate (no plain pedestal between them)
    RH = 0.1048                                   # pedestal hump radius about the quadrant axis
    def P_q(x, a, r):
        return Vector((x, AXY + r * math.sin(math.radians(a)), AXZ + r * math.cos(math.radians(a))))
    def orient(bm_, faces, mw_, want):
        # flip open-surface faces whose world normal disagrees with want(world_centre, face) -> desired direction
        bm_.normal_update(); m3 = mw_.to_3x3(); nfl = 0
        for f in faces:
            c_ = mw_ @ f.calc_center_median(); n_ = m3 @ f.normal
            if n_.dot(want(c_, f)) < 0: f.normal_flip(); nfl += 1
        return nfl
    mk = bpy.data.objects['CKPT_PED_Markings']; me = mk.data
    comps = components(me); mwk = mk.matrix_world
    iSlot = [m.name for m in me.materials].index('M_PedSlot')
    kill_f = []
    for fs, vs, mi in comps:
        xm = sum((mwk @ me.vertices[i].co).x for i in vs) / len(vs)
        if mi == iSlot and abs(xm + 0.1074) < 0.002: kill_f += fs
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.faces[i] for i in kill_f], context='FACES'); bm.to_mesh(me); bm.free(); me.update()
    nk_mk = len(kill_f)
    ss = bpy.data.objects['CKPT_PED_SlotSurrounds']; me = ss.data; mws = ss.matrix_world; mwsi = mws.inverted()
    comps = components(me); kill_f = []
    for fs, vs, mi in comps:
        xm = sum((mws @ me.vertices[i].co).x for i in vs) / len(vs)
        if abs(xm + 0.1074) < 0.004: kill_f += fs
    if 'M_PedRed' not in [m.name for m in me.materials]: me.materials.append(bpy.data.materials['M_PedRed'])
    mats_s = [m.name for m in me.materials]; sLev, sSlot, sRed = mats_s.index('M_PedLever'), mats_s.index('M_PedSlot'), mats_s.index('M_PedRed')
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.faces[i] for i in kill_f], context='FACES')
    OPEN = []; ENDS = []; SHUT = []
    def sweep(prof, a0, a1, mi, da=1.0, smooth=True):
        n = max(1, int(math.ceil((a1 - a0) / da))); rows = []
        for j in range(n + 1):
            a = a0 + (a1 - a0) * j / n
            rows.append([bm.verts.new(mwsi @ P_q(x, a, RH + h)) for x, h in prof])
        for j in range(n):
            for k in range(len(prof) - 1):
                f = bm.faces.new((rows[j][k], rows[j][k + 1], rows[j + 1][k + 1], rows[j + 1][k])); f.material_index = mi; f.smooth = smooth
                OPEN.append(f)
        return rows
    A0, A1 = -21.0, 29.0
    sweep([(-0.1124, 0.0008), (-0.1029, 0.0008)], A0, A1, sSlot, smooth=False)                    # dark channel floor
    LL = [(-0.1029, -0.0004), (-0.1029, 0.0020), (-0.1021, 0.0026), (-0.1008, 0.0028), (-0.0990, 0.0025), (-0.0968, 0.0016), (-0.0950, 0.0007), (-0.0939, 0.0002)]
    sweep(LL, A0, A1, sLev)                                                                        # thick LH rubber lip
    RL = [(-0.1159, 0.0002), (-0.1146, 0.0009), (-0.1132, 0.0014), (-0.1124, 0.0013), (-0.1124, -0.0004)]
    sweep(RL, A0, A1, sLev)                                                                        # thin RH lip
    for prof in (LL, RL):                                                                          # lip end walls at the fwd end
        vv = [bm.verts.new(mwsi @ P_q(x, A0, RH + h)) for x, h in prof]
        vv += [bm.verts.new(mwsi @ P_q(prof[-1][0], A0, RH - 0.0004)), bm.verts.new(mwsi @ P_q(prof[0][0], A0, RH - 0.0004))]
        f = bm.faces.new(vv); f.material_index = sLev; ENDS.append(f)
    def block(x0, x1, a0, a1, h, mi):
        P = [(x0, a0), (x1, a0), (x1, a1), (x0, a1)]
        lo = [bm.verts.new(mwsi @ P_q(x, a, RH - 0.0005)) for x, a in P]; hi = [bm.verts.new(mwsi @ P_q(x, a, RH + h)) for x, a in P]
        fs_ = [bm.faces.new(hi), bm.faces.new(list(reversed(lo)))]
        for k in range(4): fs_.append(bm.faces.new((lo[k], lo[(k + 1) % 4], hi[(k + 1) % 4], hi[k])))
        for f in fs_: f.material_index = mi
        SHUT.extend(fs_)
    block(-0.0937, -0.1161, 28.4, 30.6, 0.0032, sRed)                                              # red end piece over the track
    block(-0.1161, -0.1262, 28.9, 30.6, 0.0021, sRed)                                              # lower step to the RH side
    def want_track(c, f):
        dy, dz = c.y - AXY, c.z - AXZ; rad = Vector((0, dy, dz)).normalized()
        return rad + Vector((0.6 if c.x < -0.10765 else -0.6, 0, 0))
    nfl = orient(bm, OPEN, mws, want_track)
    nfl += orient(bm, ENDS, mws, lambda c, f: -Vector((0, math.cos(math.radians(A0)), -math.sin(math.radians(A0)))))
    bmesh.ops.recalc_face_normals(bm, faces=SHUT)
    bm.normal_update(); bm.to_mesh(me); bm.free(); me.update()
    ss['detail'] = ss.get('detail', '') + (' | v0.83d: parking brake track rebuilt (sim close-up, OY-NCW): open dark channel 9.5 mm, thick black rubber lip '
                                            '9 mm along the LH edge (crown 2.8 mm), thin lip on the RH edge, red end piece where the track runs into the '
                                            'flap gate top block (no gap)')
    log('brake track', 'markings faces removed', nk_mk, 'seal faces removed', len(kill_f), 'new open', len(OPEN), 'flipped', nfl)

    # ---------------- 7. flap gate + flap lever (v0.83d) ----------------
    # D-BADA + OY-NCW solved cameras (footprint, handle, slot, rail marks) and the sim close-up (shape): raised arched scale rails
    # concentric with the lever pivot, raised top block between the rails where the brake track ends, raised floor with a lined slot,
    # FLAPS at the aft end only; gate centre 4.9 mm further LH; handle 25 mm tall
    XC = -0.1100; FPY, FPZ = 3.54239, 2.27799
    def zs(y):
        if y < 3.561: return AXZ + math.sqrt(max(0.0, RH * RH - (y - AXY) ** 2))
        if y <= 3.654: return 2.405 - 0.8212 * (y - 3.561)
        return 2.3286 - 0.2623 * (y - 3.654)
    RHIT = {}
    def rhit(th):
        k_ = round(th, 4)
        if k_ in RHIT: return RHIT[k_]
        s_, c_ = math.sin(math.radians(th)), math.cos(math.radians(th)); lo_, hi_ = 0.05, 0.25
        for _ in range(60):
            m_ = 0.5 * (lo_ + hi_)
            if FPZ + m_ * c_ > zs(FPY + m_ * s_): hi_ = m_
            else: lo_ = m_
        RHIT[k_] = 0.5 * (lo_ + hi_); return RHIT[k_]
    def P_f(x, th, r):
        return Vector((x, FPY + r * math.sin(math.radians(th)), FPZ + r * math.cos(math.radians(th))))
    def radial_f(c):
        return Vector((0, c.y - FPY, c.z - FPZ)).normalized()
    fo = bpy.data.objects['CKPT_PED_FLAPS']; old = fo.data; mwf = fo.matrix_world; mwfi = mwf.inverted()
    om = [m.name for m in old.materials]; oLab = om.index('M_PedLabel')
    glyphs = []
    for fs, vs, mi in components(old):
        if mi != oLab: continue
        W_ = {i: mwf @ old.vertices[i].co for i in vs}
        cy = sum(w.y for w in W_.values()) / len(W_); cx = sum(w.x for w in W_.values()) / len(W_)
        glyphs.append((fs, W_, cx, cy))
    me = bpy.data.meshes.new('CKPT_PED_FLAPS_v2')
    navy = bpy.data.materials.get('M_PedNavy')
    if navy is None:
        navy = bpy.data.materials['M_PedBody'].copy(); navy.name = 'M_PedNavy'; navy.diffuse_color = (0.045, 0.07, 0.17, 1.0)
    for nm in ('M_PedBody', 'M_PedSlot', 'M_PedLabel', 'M_PedGrey', 'M_PedRed', 'M_PedNavy'): me.materials.append(bpy.data.materials[nm])
    fBody, fSlot, fLab, fGrey, fRed, fNavy = range(6)
    bm = bmesh.new()
    UP = []; SOLID = []; LINER = []; AFTW = []
    def V(p): return bm.verts.new(mwfi @ p)
    def quad(a, b, c, d, mi, lst, sm=False):
        f = bm.faces.new((a, b, c, d)); f.material_index = mi; f.smooth = sm; lst.append(f); return f
    def loft_box(xi, xo, ths, rtop, rbot_fn, mi):
        rows = []; mine = []
        for th in ths:
            rt = rtop(th); rb = min(rbot_fn(th), rt - 0.0015)
            rows.append([V(P_f(xi, th, rb)), V(P_f(xo, th, rb)), V(P_f(xo, th, rt)), V(P_f(xi, th, rt))])
        for j in range(len(rows) - 1):
            a, b = rows[j], rows[j + 1]
            for k in range(4): quad(a[k], a[(k + 1) % 4], b[(k + 1) % 4], b[k], mi, mine)
        for cap in (rows[0], list(reversed(rows[-1]))):
            f = bm.faces.new(cap); f.material_index = mi; mine.append(f)
        SOLID.append(mine)
    RT_RAIL = 0.1375; TH0, TH1 = 3.6, 62.0; FH = 0.006; RT_END = 0.1395
    rtop_rail = lambda th: RT_RAIL + (RT_END - RT_RAIL) * max(0.0, (14.0 - th) / (14.0 - TH0))
    ths = [TH0 + (TH1 - TH0) * k / 40 for k in range(41)]
    rb = lambda th: rhit(th) - 0.004
    for sgn in (1, -1):                                                     # scale rails, 8 mm, inner faces 51.6 mm apart
        xi, xo = XC + sgn * 0.0258, XC + sgn * 0.0338
        loft_box(xi, xo, ths, rtop_rail, rb, fBody)
        for e0, e1 in ((0.0007, 0.0013), (0.0067, 0.0073)):                  # light edge lines on the rail tops
            x0, x1 = XC + sgn * (0.0258 + e0), XC + sgn * (0.0258 + e1)
            prev = None
            for th in [TH0 + 1.5 + (TH1 - TH0 - 3.0) * k / 40 for k in range(41)]:
                row = (V(P_f(x0, th, rtop_rail(th) + 0.0002)), V(P_f(x1, th, rtop_rail(th) + 0.0002)))
                if prev: quad(prev[0], prev[1], row[1], row[0], fLab, UP)
                prev = row
    TB1 = 22.0                                                              # v0.83f: dark face sloping DOWN from the brake-track end to the floor just ahead of the handle at 0 (the author, sim + left-seat photos)
    RA, RB = rhit(TH0) + 0.0025, rhit(TB1) + FH
    rslope = lambda th: RA + (RB - RA) * (th - TH0) / (TB1 - TH0)
    loft_box(XC - 0.0258, XC + 0.0258, [TH0 + (TB1 - TH0) * k / 14 for k in range(15)], rslope, rb, fNavy)
    def patch(x0, x1, th0, th1, rfn, mi):
        quad(V(P_f(x0, th0, rfn(th0))), V(P_f(x1, th0, rfn(th0))), V(P_f(x1, th1, rfn(th1))), V(P_f(x0, th1, rfn(th1))), mi, UP)
    patch(-0.1258, -0.1190, 4.4, 6.4, lambda th: rslope(th) + 0.0002, fRed)       # red mark at the top of the sloped face (OY-NCW)
    S0, S1, HW = 23.4, 55.4, 0.0050                                         # stadium slot, stem travel 26.2..52.5 deg
    dxs = [-0.0258, -0.015, -0.0075, -0.0050, -0.0035, -0.0018, 0.0, 0.0018, 0.0035, 0.0050, 0.0075, 0.015, 0.0258]
    fl_ths = [TB1 + (TH1 - TB1) * k / 82 for k in range(83)]
    grid = [[V(P_f(XC + dx, th, rhit(th) + FH)) for dx in dxs] for th in fl_ths]
    def in_slot(dxm, thm):
        r_ = rhit(thm); arc = lambda t: math.radians(t) * r_
        if thm < S0 or thm > S1: return False
        cap0 = arc(S0) + HW; cap1 = arc(S1) - HW; s_ = arc(thm)
        if s_ < cap0: return dxm * dxm + (s_ - cap0) ** 2 < HW * HW
        if s_ > cap1: return dxm * dxm + (s_ - cap1) ** 2 < HW * HW
        return abs(dxm) < HW
    for j in range(len(fl_ths) - 1):
        for k in range(len(dxs) - 1):
            if in_slot(0.5 * (dxs[k] + dxs[k + 1]), 0.5 * (fl_ths[j] + fl_ths[j + 1])): continue
            quad(grid[j][k], grid[j][k + 1], grid[j + 1][k + 1], grid[j + 1][k], fBody, UP)
    lowrow = [V(P_f(XC + dx, TH1, rhit(TH1) - 0.002)) for dx in dxs]
    for k in range(len(dxs) - 1): quad(grid[-1][k], lowrow[k], lowrow[k + 1], grid[-1][k + 1], fBody, AFTW)
    outline = []
    r0 = rhit(S0); r1 = rhit(S1); ca0 = S0 + math.degrees(HW / r0); ca1 = S1 - math.degrees(HW / r1)
    for k in range(9):
        t = math.pi * k / 8; outline.append((-HW * math.cos(t), ca1 + math.degrees(HW * math.sin(t) / r1)))
    for k in range(9):
        t = math.pi * k / 8; outline.append((HW * math.cos(t), ca0 - math.degrees(HW * math.sin(t) / r0)))
    top = [V(P_f(XC + dx, th, rhit(th) + FH)) for dx, th in outline]
    bot = [V(P_f(XC + dx, th, rhit(th) + 0.0004)) for dx, th in outline]
    for k in range(len(outline)):
        quad(top[k], top[(k + 1) % len(outline)], bot[(k + 1) % len(outline)], bot[k], fGrey, LINER)
    f = bm.faces.new(bot); f.material_index = fGrey; UP.append(f)
    sv = Vector((0, 1, -0.8212)).normalized(); nv = Vector((0, 0.8212, 1.0)).normalized()
    DET = {'0': 26.2, '12': 34.6, '20': 43.7, '32': 52.5}; OLDY = {'0': 3.6064, '12': 3.6188, '20': 3.6326, '32': 3.6460}
    groups = {}
    for fs, W_, cx, cy in glyphs:
        if cy < 3.585: continue                                             # drop the fwd FLAPS word (photos show FLAPS only at the aft end)
        if cy > 3.636 and abs(cx + 0.11489) < 0.01: key = ('FLAPS', 0)
        else:
            lab = min(DET, key=lambda k: abs(OLDY[k] - cy)); key = (lab, 1 if cx > -0.11489 else -1)
        groups.setdefault(key, []).append((fs, W_))
    new_faces = 0
    for key, items in groups.items():
        allW = [w for _, W_ in items for w in W_.values()]
        c = sum(allW, Vector()) / len(allW)
        for fs, W_ in items:
            vmap = {}
            for i, w in W_.items():
                o_ = w - c; ox, os_, oh = o_.x, o_.dot(sv), o_.dot(nv)
                if key[0] == 'FLAPS':
                    th = 60.4 + math.degrees(os_ / rhit(60.4)); vmap[i] = V(P_f(XC + (c.x + 0.11489) + ox, th, rhit(th) + FH + 0.0005 + oh))
                else:
                    sg = key[1]; ocx = -0.0862 if sg > 0 else -0.1436
                    th = DET[key[0]] + math.degrees(os_ / RT_RAIL)
                    vmap[i] = V(P_f(XC + sg * 0.0298 + (c.x - ocx) + ox, th, rtop_rail(th) + 0.0004 + oh))
            for fi in fs:
                f = bm.faces.new([vmap[i] for i in old.polygons[fi].vertices]); f.material_index = fLab; UP.append(f); new_faces += 1
    for mine in SOLID: bmesh.ops.recalc_face_normals(bm, faces=mine)
    nfl = orient(bm, UP, mwf, lambda c, f: radial_f(c))
    nfl += orient(bm, AFTW, mwf, lambda c, f: Vector((0, math.cos(math.radians(TH1)), -math.sin(math.radians(TH1)))))
    def want_liner(c, f):
        th = math.degrees(math.atan2(c.y - FPY, c.z - FPZ)); thc = min(max(th, ca0), ca1)
        tgt = P_f(XC, thc, math.hypot(c.y - FPY, c.z - FPZ)); return tgt - c
    nfl += orient(bm, LINER, mwf, want_liner)
    bm.normal_update(); bm.to_mesh(me); bm.free(); me.update()
    fo.data = me; me.name = 'CKPT_PED_FLAPS'
    fo['detail'] = ('FLAPS gate v2 (v0.83d): raised scale rails 8 mm wide, tops arched on a 137.5 mm radius about the lever pivot (up to ~27 mm '
                    'above the slope, rising to a 5 mm forward end), 0 / 12 / 20 / 32 on the rail tops at the detents with light edge lines, dark-navy face between the '
                    'rails sloping down from the parking-brake track end to the floor ahead of the handle (red mark; v0.83f, the author), raised floor 6 mm with a light-lined stadium slot, FLAPS at the aft end; '
                    'centre 4.9 mm LH of v0.82 - footprint, handle and slot from the D-BADA / OY-NCW solved cameras, shape from the sim close-up; '
                    'heights ESTIMATED')
    log('flap gate v2', len(me.vertices), len(me.polygons), 'glyph groups', sorted(str(k) for k in groups), 'glyph faces', new_faces, 'flipped', nfl)
    fl = bpy.data.objects['CKPT_PED_FLAP']; me = fl.data
    fl.location.x = XC
    hm = [i for i, m in enumerate(me.materials) if m and m.name in ('M_PedWhite', 'M_PedGrey')]
    hv = sorted({v for p in me.polygons if p.material_index in hm for v in p.vertices})
    z0 = min(me.vertices[i].co.z for i in hv); z1 = max(me.vertices[i].co.z for i in hv)
    n0, n1 = z0 - 0.006, z1 + 0.005
    for i in hv:
        co = me.vertices[i].co; co.z = n0 + (co.z - z0) * (n1 - n0) / (z1 - z0)
    gi = [i for i, m in enumerate(me.materials) if m and m.name == 'M_PedGrey']; wi = [i for i, m in enumerate(me.materials) if m and m.name == 'M_PedWhite'][0]
    for p in me.polygons:
        if p.material_index in gi: p.material_index = wi
    ys = [me.vertices[i].co.y for i in hv]; ya = min(ys) - 0.0002; zc = 0.5 * (n0 + n1) - 0.002
    li = [i for i, m in enumerate(me.materials) if m and m.name == 'M_PedLever'][0]
    bmh = bmesh.new(); bmh.from_mesh(me)
    ring = [bmh.verts.new((0.002 * math.cos(2 * math.pi * k / 12), ya, zc + 0.002 * math.sin(2 * math.pi * k / 12))) for k in range(12)]
    fdot = bmh.faces.new(ring); fdot.material_index = li; bmh.normal_update()
    if fdot.normal.y > 0: fdot.normal_flip()
    bmh.to_mesh(me); bmh.free()
    me.update()
    fl['detail'] = fl['detail'].split(' | v0.83d')[0] + (' | v0.83d: centred in the new gate (x -0.110), white handle 25 mm tall (was 14), all white with a dark screw on the aft face, '
                                                         'D-BADA / OY-NCW / sim close-up')
    log('flap lever', 'handle z %.4f-%.4f -> %.4f-%.4f' % (z0, z1, n0, n1))

    bpy.ops.wm.save_mainfile()
    LOG['saved'] = bpy.data.filepath; LOG['ok'] = True
except Exception:
    LOG['ok'] = False; LOG['err'] = traceback.format_exc()[-3000:]
LOG['t'] = round(time.time() - LOG['t0'], 1)
json.dump(LOG, open(LP, 'w'), indent=1)
print('V083_BUILD_DONE', LOG.get('ok'))
