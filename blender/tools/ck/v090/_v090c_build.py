# DO328JET v0.90c review patch (batch C, 2026-10-20 - the author's v0.90b sim check).  Edits in place; ARGS {'do': [...]}.  Review build: run through
# tools/ck/gearpb/_gp_rend2.py (never saves).  Sections:
#   floor    'the step up into the cockpit is correct however I don't believe the floor should move up again in front of the seats': the
#            forward floor CKPT_Floor drops to the aft level (WL 2.048, object z 0.123 -> 0.008), CKPT_FloorAft's 115 mm riser at STA 3.805
#            collapsed, the rudder-pedal group (arms + pads, boxes, channels, cranks, placards) moved down with the floor, column boots and
#            footwell walls extended down.  CKPT_NLGHump (top 2.11 over the nose-gear bay, |BL| <= 0.36, STA 2.9 - 3.8) left as it is (it
#            now shows ~6 cm above the floor beside the pedestal - option A; option B = lower the bay roof)
#   ldgemg   'the emergency gear lever can be stowed and sit flush with the throttle quadrant': stowed -28.8 -> -39.8 deg (grip resting
#            on the blank panel / quadrant front: inside test on every vertex - -40 touches the blank panel, -44 went 4 mm into it),
#            pulled stays -11.3 deg (anim_pts delta 17.54 -> 28.5)
#   dzus     'the display switching panel and the blank panel beneath it use the same fasteners on the audio panels': CKPT_PED_SELECT /
#            _BLANK_C screw heads replaced by copies of the AV-850A Dzus stud (black collar + slotted face) at the same centres, flush
#   hump     'the shape of throttle quadrant is the hump part while pedestal itself retains a different shape': the pedestal body's top
#            corners and the light rim follow a smooth line STA 3.40 - 3.65 (cubic: the upper-face slope easing into the aft-panel
#            slope) instead of the hump; the quadrant hump becomes its own shell (CKPT_PED_TQHump, navy, 10 mm inside the rim) with the
#            unchanged hump top, so every lever, slot and marking stays where it is
#   rivets   'the blank panel above the audio panels and cdu could use 5 rivets on either side' (UHQ): 5 domed rivets on the strip above
#            each audio panel (pitch 29 mm, mid-strip)
#   slip     'the edge of [the window frame] should touch the edge of the turn coordinator not the middle': slip indicators 32 mm
#            inboard (from the sim eye the end-piece tip projects to BL 0.46, the slip's outboard end was 0.492)
#   mic      'can you confirm that there is actually this bezel around the audio panel mic selector? In the reference photos it looks
#            like painted lines with a two tone button' (UHQ + 'More pedastal'): the raised grey hood + frame around each MIC key removed,
#            a painted U outline (legend white, open at the top) around each key, lamp-lens bar on the key face taller (two-tone key)
#   sel      reversionary (display select) panel layout from the UHQ ('UHQ for the reversionary panel') and 'More pedastal' (face-on):
#            knob columns at +-40.4 mm (were +-45.8; both photos agree within 0.5 mm), side labels 2 mm closer to their knob
#   txt      audio-panel legends widened (same height) where the UHQ shows them wider; nothing made smaller
import bpy, bmesh, math, json
from mathutils import Vector, Matrix, Euler
from mathutils.bvhtree import BVHTree
A_ = globals().get('ARGS', {}) or {}
DO = set(A_.get('do', ['floor', 'ldgemg', 'dzus', 'hump', 'rivets', 'slip', 'mic', 'sel', 'txt']))
NP = Vector((0, 0.58, 0.81)).normalized(); EX = Vector((1, 0, 0)); EY = NP.cross(EX)
if EY.z < 0: EY = -EY
R_ = {'do': sorted(DO)}
D = bpy.data
def own(o):
    if o.data.users > 1: o.data = o.data.copy()
    return o.data
def wverts(o): mw = o.matrix_world; return [mw @ v.co for v in o.data.vertices]
# ---------------------------------------------------------------------------------------------------------------------------- floor
if 'floor' in DO:
    DZ = A_.get('floor_dz', -0.115); r = {}
    fl = D.objects['CKPT_Floor']; fl.location.z += DZ; r['floor_z'] = round(fl.location.z, 4)
    fa = D.objects['CKPT_FloorAft']; me = own(fa); mi = fa.matrix_world.inverted(); n = 0
    top = max((fa.matrix_world @ v.co).z for v in me.vertices)
    lvl = 2.048
    for v in me.vertices:
        p = fa.matrix_world @ v.co
        if p.z > lvl + 0.002: v.co = mi @ Vector((p.x, p.y, lvl)); n += 1
    me.update(); r['aft_riser_verts'] = n; r['aft_top_was'] = round(top, 4)
    grp = ['CKPT_PedalArm_L1', 'CKPT_PedalArm_L2', 'CKPT_PedalArm_R1', 'CKPT_PedalArm_R2', 'CKPT_PedalBox_L', 'CKPT_PedalBox_R',
           'CKPT_PedalChannel_L1', 'CKPT_PedalChannel_L2', 'CKPT_PedalChannel_R1', 'CKPT_PedalChannel_R2', 'CKPT_PedalCrank_L', 'CKPT_PedalCrank_R',
           'CKPT_PedalPlacard_L', 'CKPT_PedalPlacard_R']
    for nm in grp:
        o = D.objects.get(nm)
        if o: o.location.z += DZ
    r['pedal_group'] = len(grp)
    ext = {}
    for nm in ('CKPT_ColumnBoot_L', 'CKPT_ColumnBoot_R', 'CKPT_FootwellWall_L', 'CKPT_FootwellWall_R'):
        o = D.objects[nm]; me = own(o); mw = o.matrix_world; mi = mw.inverted(); k = 0
        for v in me.vertices:
            p = mw @ v.co
            if p.z < 2.175: v.co = mi @ (p + Vector((0, 0, DZ))); k += 1
        me.update(); ext[nm] = k
    r['extended'] = ext
    R_['floor'] = r
# ---------------------------------------------------------------------------------------------------------------------------- ldgemg
if 'ldgemg' in DO:
    o = D.objects['CKPT_PED_LDGEMG']; old = math.degrees(o.rotation_euler.x); new = A_.get('ldgemg_deg', -39.8); pulled = -11.3
    o.rotation_euler.x = math.radians(new)
    q = list(o['anim_pts']); q[4] = round(pulled - new, 4); o['anim_pts'] = q
    o['rest'] = '%.1f deg' % new; o['positions'] = 'stowed %.1f (flush on the quadrant, v0.90c) / pulled %.1f deg' % (new, pulled)
    o['clip_keys'] = 'f0 %.1f deg / f100 %.1f deg' % (new, pulled)
    R_['ldgemg'] = dict(old=round(old, 2), new=new, anim_pts=q)
# ---------------------------------------------------------------------------------------------------------------------------- dzus
def islands_of(o, mats):
    me = o.data; mi = {i for i, m in enumerate(me.materials) if m and m.name in mats}
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); seen = set(); out = []
    for f in bm.faces:
        if f.material_index not in mi or f.index in seen: continue
        st = [f]; seen.add(f.index); isl = []
        while st:
            g = st.pop(); isl.append(g.index)
            for e in g.edges:
                for h in e.link_faces:
                    if h.index not in seen and h.material_index in mi: seen.add(h.index); st.append(h)
        out.append(isl)
    bm.free(); return out
def panel_h0(o, mat='M_PedUnit'):
    """height (along NP) of the panel's face plane: its largest face of `mat` facing NP"""
    me = o.data; mw = o.matrix_world; N3 = mw.to_3x3().inverted().transposed()
    best = max((p for p in me.polygons if me.materials[p.material_index] and me.materials[p.material_index].name == mat
                and (N3 @ p.normal).normalized().dot(NP) > 0.99), key=lambda p: p.area)
    return (mw @ best.center).dot(NP)
def isl_centre(o, ix):
    me = o.data; mw = o.matrix_world; P = [mw @ me.vertices[v].co for f in ix for v in me.polygons[f].vertices]
    return sum(P, Vector()) / len(P)
if 'dzus' in DO:
    # source: the AV-850A upper-outboard Dzus stud.  Its head is flush in a hole of the faceplate: black slotted collar (M_PedSlot) + ring
    # (M_PedKnob) at the surface, a dark gap ring round it.  The heads (faces at / above the surface, r <= 4.8 mm) are copied; the gap ring
    # becomes a dark annulus (M_PedScreen, r 4.7 - 5.5 mm) laid on the target face, so no hole has to be cut in the target panels.
    au = D.objects['CKPT_PED_AUDIO_L']; am = au.data; aw = au.matrix_world; H0a = panel_h0(au)
    cs = [(isl_centre(au, ix), ix) for ix in islands_of(au, {'M_PedSlot'})]
    big = max([c for c in cs if len(c[1]) > 40], key=lambda c: c[0].x + c[0].z)          # upper-outboard stud (L panel: +x, high)
    c0 = big[0] - NP * (big[0].dot(NP) - H0a)                                              # stud centre on the face plane
    an = [m.name if m else '' for m in am.materials]
    SV = []; SF = []; SM = []; vm = {}
    for p in am.polygons:
        if an[p.material_index] not in ('M_PedSlot', 'M_PedKnob'): continue
        P = [aw @ am.vertices[v].co for v in p.vertices]
        d = aw @ p.center - c0
        if (d - NP * d.dot(NP)).length > 0.0048 or min((q - c0).dot(NP) for q in P) < -0.0001: continue
        idx = []
        for v, q in zip(p.vertices, P):
            if v not in vm: vm[v] = len(SV); SV.append(q - c0)
            idx.append(vm[v])
        SF.append(idx); SM.append(an[p.material_index])
    RING = (0.0047, 0.0055, 0.00011, 40)                                                  # dark gap ring, above the target face's 0.07 mm
    rep = {'stud_faces': len(SF), 'stud_top_mm': round(max(p.dot(NP) for p in SV) * 1000, 3), 'stud_r_mm': round(max((p - NP * p.dot(NP)).length for p in SV) * 1000, 2)}
    LIFT = A_.get('dzus_lift', 0.00008)
    for nm in ('CKPT_PED_SELECT', 'CKPT_PED_BLANK_C'):
        o = D.objects[nm]; me = own(o); mw = o.matrix_world; mi = mw.inverted(); H0t = panel_h0(o)
        scr = islands_of(o, {'M_PedScrew'}); centres = [isl_centre(o, ix) for ix in scr]
        kill = {f for ix in scr for f in ix}
        for ix in islands_of(o, {'M_PedSlot', 'M_PedGrey'}):                    # slots + the grey washers under the old screws
            if any((isl_centre(o, ix) - k).length < 0.003 for k in centres): kill |= set(ix)
        bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.faces[i] for i in kill], context='FACES')
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
        names = [m.name if m else '' for m in me.materials]
        for m in set(SM) | {'M_PedScreen'}:
            if m not in names: me.materials.append(D.materials[m]); names.append(m)
        added = 0
        for c in centres:
            ct0 = c - NP * (c.dot(NP) - H0t)
            vs = [bm.verts.new(mi @ (ct0 + p + NP * LIFT)) for p in SV]
            for idx, m in zip(SF, SM):
                try:
                    f = bm.faces.new([vs[i] for i in idx]); f.material_index = names.index(m); f.smooth = False; added += 1
                except ValueError: pass
            r0, r1, hr, ns = RING; ri = []; ro = []
            for k in range(ns):
                t = 2 * math.pi * k / ns; d = EX * math.cos(t) + EY * math.sin(t)
                ri.append(bm.verts.new(mi @ (ct0 + d * r0 + NP * hr))); ro.append(bm.verts.new(mi @ (ct0 + d * r1 + NP * hr)))
            for k in range(ns):
                k2 = (k + 1) % ns; f = bm.faces.new([ri[k], ri[k2], ro[k2], ro[k]])        # EX x EY = -NP: this order faces +NP; f.material_index = names.index('M_PedScreen'); f.smooth = False; added += 1
        bm.normal_update(); bm.to_mesh(me); bm.free(); me.update()
        rep[nm] = dict(screws=len(centres), faces_removed=len(kill), faces_added=added, h0=round(H0t, 5))
    R_['dzus'] = rep
# ---------------------------------------------------------------------------------------------------------------------------- hump
if 'hump' in DO:
    YA, YB, INSET = A_.get('hump_ya', 3.40), A_.get('hump_yb', 3.65), A_.get('hump_inset', 0.010)
    po = D.objects['CKPT_Pedestal']; me = own(po); mw = po.matrix_world; mi = mw.inverted()
    W = [mw @ v.co for v in me.vertices]
    rings = {}
    for i, p in enumerate(W): rings.setdefault(round(p.y, 4), []).append(i)
    ys = sorted(rings)
    def corner(y):                                   # top-corner (z, half-width) of the ORIGINAL body at station y (linear in rings)
        for a, b in zip(ys[:-1], ys[1:]):
            if a <= y <= b:
                def zw(k): ix = rings[k]; t = max(ix, key=lambda i: W[i].z); return W[t].z, abs(W[t].x)
                za, wa = zw(a); zb, wb = zw(b); t = (y - a) / max(1e-9, b - a); return za + (zb - za) * t, wa + (wb - wa) * t
        return None
    z0, _ = corner(YA); z1, _ = corner(YB)
    s0 = (corner(YA)[0] - corner(YA - 0.03)[0]) / 0.03; s1 = (corner(YB + 0.03)[0] - corner(YB)[0]) / 0.03
    Lh = YB - YA
    def line(y):
        t = (y - YA) / Lh; h00 = 2*t**3 - 3*t**2 + 1; h10 = t**3 - 2*t**2 + t; h01 = -2*t**3 + 3*t**2; h11 = t**3 - t**2
        return h00 * z0 + h10 * Lh * s0 + h01 * z1 + h11 * Lh * s1
    prof = []; nb = 0
    for y in ys:
        if not (YA < y < YB): continue
        zc, wc = corner(y); zl = line(y); prof.append((round(y, 3), round((zc - zl) * 1000, 1)))
        for i in rings[y]:
            if W[i].z > zl and W[i].z > 2.2: me.vertices[i].co = mi @ Vector((W[i].x, W[i].y, zl)); nb += 1
    me.update()
    tr = D.objects['CKPT_PedestalTrim']; tm = own(tr); tw = tr.matrix_world; ti = tw.inverted(); nt = 0
    for v in tm.vertices:
        p = tw @ v.co
        if YA < p.y < YB and abs(p.x) > 0.10:
            c = corner(p.y)
            if c is None: continue
            dz = line(p.y) - c[0]
            if dz < 0: v.co = ti @ (p + Vector((0, 0, dz))); nt += 1
    tm.update()
    # the quadrant hump shell: unchanged hump top, side walls down to the new rim line, INSET inside the rim
    V = []; F = []
    for y in ys:
        if not (YA <= y <= YB): continue
        zc, wc = corner(y); zl = line(y) - 0.002; w = wc - INSET
        b = len(V); V += [(-w, y, zc), (w, y, zc), (w, y, zl), (-w, y, zl)]
        if b: F += [(b - 4, b - 3, b + 1, b), (b - 3, b - 2, b + 2, b + 1), (b - 1, b - 4, b, b + 3)]
    hm = D.meshes.new('CKPT_PED_TQHump'); hm.from_pydata(V, [], F); hm.update()
    hm.materials.append(D.materials['M_PedBody'])
    ho = D.objects.new('CKPT_PED_TQHump', hm); po.users_collection[0].objects.link(ho)
    ho['detail'] = 'Throttle-quadrant hump shell (v0.90c batch C): the pedestal body and rim follow a smooth line STA %.2f-%.2f, the hump top (unchanged) stands on its own walls %d mm inside the rim' % (YA, YB, INSET * 1000)
    for k in ('reg_dz', 'cr_dz'):
        if k in po: ho[k] = po[k]
    R_['hump'] = dict(ya=YA, yb=YB, slopes=[round(s0, 3), round(s1, 3)], body_verts=nb, trim_verts=nt, hump_height_mm=max(h for _, h in prof) if prof else 0,
                      profile_mm=prof[::6], shell_faces=len(F))
# ---------------------------------------------------------------------------------------------------------------------------- rivets
if 'rivets' in DO:
    # UHQ (camera A4 + the cockpit registration 0.163 m): 5 domed heads above each audio panel, pitch 31.8 / 31.9 mm, centred on the
    # panel, mid-way across the visible strip between the main-panel edge (STA ~3.188) and the audio panel top
    po = D.objects['CKPT_Pedestal']; dg = bpy.context.evaluated_depsgraph_get(); oe = po.evaluated_get(dg); pm = oe.to_mesh()
    BV = BVHTree.FromPolygons([tuple(po.matrix_world @ v.co) for v in pm.vertices], [list(p.vertices) for p in pm.polygons], all_triangles=False); oe.to_mesh_clear()
    V = []; F = []; pts = []
    RR, HH, SEG, PITCH = A_.get('rivet_r', 0.0024), A_.get('rivet_h', 0.0009), 16, A_.get('rivet_pitch', 0.032)
    Y0 = A_.get('rivet_y0', 3.188)
    for side, au in ((1, 'CKPT_PED_AUDIO_L'), (-1, 'CKPT_PED_AUDIO_R')):
        a = D.objects[au]; P = wverts(a)
        ymin = min(p.y for p in P); cx = (min(p.x for p in P) + max(p.x for p in P)) / 2
        for k in range(5):
            x = cx + (k - 2) * PITCH
            hits = []
            for j in range(60):
                y = Y0 + j * 0.0005
                if y > ymin - 0.0015: break
                h = BV.ray_cast(Vector((x, y, 2.7)), Vector((0, 0, -1)), 0.5)
                if h[0] is not None and h[1].normalized().dot(NP) > 0.95: hits.append(h)
            if not hits: continue
            h = hits[len(hits) // 2]; c = h[0]; n = h[1].normalized()
            e1 = n.orthogonal().normalized(); e2 = n.cross(e1); b = len(V)
            V.append(tuple(c + n * HH))
            for ring, (rf, hf) in enumerate(((0.55, 0.75), (0.85, 0.35), (1.0, 0.0))):
                for s_ in range(SEG):
                    t = 2 * math.pi * s_ / SEG; V.append(tuple(c + (e1 * math.cos(t) + e2 * math.sin(t)) * RR * rf + n * (HH * hf + 0.0001)))
            for s_ in range(SEG):
                s2 = (s_ + 1) % SEG; F.append((b, b + 1 + s_, b + 1 + s2))
                for ring in range(2):
                    o0 = b + 1 + ring * SEG; o1 = o0 + SEG; F.append((o0 + s_, o1 + s_, o1 + s2, o0 + s2))
            pts.append([round(q * 1000, 1) for q in c] + [len(hits)])
    rm = D.meshes.new('CKPT_PED_TopRivets'); rm.from_pydata(V, [], F); rm.update()
    for p in rm.polygons: p.use_smooth = True
    rm.materials.append(D.materials.get('M_PedScrew') or D.materials['M_PedUnit'])
    ro = D.objects.new('CKPT_PED_TopRivets', rm); po.users_collection[0].objects.link(ro)
    for k in ('reg_dz', 'cr_dz'):
        if k in po: ro[k] = po[k]
    ro['detail'] = '5 domed rivets on the strip above each audio panel (UHQ: pitch %.0f mm, centred on the panel; v0.90c batch C), r %.1f mm' % (PITCH * 1000, RR * 1000)
    R_['rivets'] = dict(n=len(pts), pts_mm=pts)
# ---------------------------------------------------------------------------------------------------------------------------- slip
if 'slip' in DO:
    DX = A_.get('slip_dx', 0.032); r = {}
    for s, sx in (('L', 1.0), ('R', -1.0)):
        o = D.objects['CKPT_SlipInd_' + s]; o.location.x -= sx * DX
        bpy.context.view_layer.update(); cs = [o.matrix_world @ Vector(c) for c in o.bound_box]
        r[s] = [round(min(c.x for c in cs), 4), round(max(c.x for c in cs), 4)]
    R_['slip'] = r
# ---------------------------------------------------------------------------------------------------------------------------- mic
KEYS = ('EMER', 'PA', 'INT', 'HF', 'AUX', 'VHF2', 'VHF1')
if 'mic' in DO:
    G = A_.get('mic', {}); GAP, LW, RC, BARH, HL = G.get('gap', 0.0007), G.get('w', 0.0006), G.get('rc', 0.0012), G.get('bar_h', 0.0015), G.get('h', 0.00009)
    rep = {}; done_mesh = set()
    for S in ('L', 'R'):
        au = D.objects['CKPT_PED_AUDIO_' + S]; me = own(au); mw = au.matrix_world; mi = mw.inverted(); H0 = panel_h0(au)
        names = [m.name if m else '' for m in me.materials]
        kb = {}
        for k in KEYS:
            ko = D.objects['CKPT_PED_AUDIO_%s_%s' % (S, k)]; km = ko.data; kw = ko.matrix_world
            kn = [m.name if m else '' for m in km.materials]
            P = [kw @ km.vertices[v].co for p in km.polygons if kn[p.material_index] == 'M_PedKey' for v in p.vertices]
            kb[k] = (min(p.x for p in P), max(p.x for p in P), min(p.dot(EY) for p in P), max(p.dot(EY) for p in P))
        # 1) hood: the grey islands over the key row (frame round each key + lip over its top)
        va = min(b[2] for b in kb.values()); vb = max(b[3] for b in kb.values())
        kill = set(); nh = 0
        for ix in islands_of(au, {'M_PedGrey'}):
            P = [mw @ me.vertices[v].co for f in ix for v in me.polygons[f].vertices]
            u0, u1 = min(p.x for p in P), max(p.x for p in P); v0, v1 = min(p.dot(EY) for p in P), max(p.dot(EY) for p in P)
            if v0 > va - 0.003 and v1 < vb + 0.003 and any(u0 - 0.001 < (b[0] + b[1]) / 2 < u1 + 0.001 for b in kb.values()):
                kill |= set(ix); nh += 1
        # labels below the keys (the U must clear them)
        lab = [(mw @ p.center) for p in me.polygons if names[p.material_index] == 'M_PedLabel']
        bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.faces[i] for i in kill], context='FACES')
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
        li = names.index('M_PedLabel'); clear = []
        # 2) painted U outline round each key, open at the top (UHQ / 'More pedastal')
        for k, (ua, ub, vlo, vhi) in kb.items():
            below = [c.dot(EY) for c in lab if ua - 0.002 < c.x < ub + 0.002 and c.dot(EY) < vlo]
            g = GAP
            if below:
                top_lab = max(below) + 0.0006                                     # label face centres; their glyph tops ~0.6-1.2 mm higher
                g = min(GAP, max(0.0003, vlo - top_lab - 0.0010 - LW))
            d = g + LW / 2; xl, xr, yb, yt = ua - d, ub + d, vlo - d, vhi
            path = [(xl, yt), (xl, yb + RC)]
            for j in range(1, 7): t = math.pi + (math.pi / 2) * j / 6; path.append((xl + RC + RC * math.cos(t), yb + RC + RC * math.sin(t)))
            path.append((xr - RC, yb))
            for j in range(1, 7): t = 1.5 * math.pi + (math.pi / 2) * j / 6; path.append((xr - RC + RC * math.cos(t), yb + RC + RC * math.sin(t)))
            path.append((xr, yt))
            L_ = []; R2 = []
            for i, (u, v) in enumerate(path):
                a_ = path[max(0, i - 1)]; b_ = path[min(len(path) - 1, i + 1)]
                tu, tv = b_[0] - a_[0], b_[1] - a_[1]; ln = math.hypot(tu, tv); tu, tv = tu / ln, tv / ln
                nu, nv = -tv, tu
                for lst, sgn in ((L_, 1), (R2, -1)):
                    q = EX * (u + sgn * nu * LW / 2) + EY * (v + sgn * nv * LW / 2) + NP * (H0 + HL)
                    lst.append(bm.verts.new(mi @ q))
            for i in range(len(path) - 1):
                f = bm.faces.new([L_[i], L_[i + 1], R2[i + 1], R2[i]]); f.material_index = li; f.smooth = False   # faces +NP (EX x EY = -NP)
            clear.append(round((g) * 1000, 2))
        bm.normal_update(); bm.to_mesh(me); bm.free(); me.update()
        # 3) taller lamp lens on each key face (keeps its top edge): keys + their _Lit nodes
        nb = 0
        for k in KEYS:
            for nm in ('CKPT_PED_AUDIO_%s_%s' % (S, k), 'CKPT_PED_AUDIO_%s_%s_Lit' % (S, k)):
                ko = D.objects.get(nm)
                if not ko or ko.data.name in done_mesh: continue
                km = ko.data; done_mesh.add(km.name); kn = [m.name if m else '' for m in km.materials]
                bars = {i for i, m in enumerate(kn) if m in ('M_PedKeyBar', 'M_PedAmber', 'M_OH_LitW', 'M_OH_LitA', 'M_OH_LitG')}
                bv = {v for p in km.polygons if p.material_index in bars for v in p.vertices}
                ov = {v for p in km.polygons if p.material_index not in bars for v in p.vertices}
                bv -= ov
                if not bv: continue
                ey_l = (ko.matrix_world.inverted().to_3x3() @ EY).normalized()
                vv = [km.vertices[v].co.dot(ey_l) for v in bv]; top = max(vv); h = top - min(vv)
                if h < 1e-5: continue
                kf = BARH / h
                for v in bv:
                    c = km.vertices[v].co; dv = top - c.dot(ey_l); km.vertices[v].co = c + ey_l * (dv - dv * kf)
                km.update(); nb += 1
        rep[S] = dict(hood_islands=nh, hood_faces=len(kill), u_gap_mm=clear, bar_meshes=nb)
    R_['mic'] = rep
# ---------------------------------------------------------------------------------------------------------------------------- sel
if 'sel' in DO:
    G = A_.get('sel', {}); PULL = G.get('pull', 0.002)
    so = D.objects['CKPT_PED_SELECT']; me = own(so); mw = so.matrix_world; mi = mw.inverted()
    grp = {}
    for c in so.children:
        cs = [c.matrix_world @ Vector(b) for b in c.bound_box]; x = sum((q.x for q in cs)) / 8
        grp.setdefault(round(x, 2), []).append((x, c))
    cols = {sum(x for x, _ in g) / len(g): [c for _, c in g] for g in grp.values()}  # actual column x -> knobs
    cx = sorted(cols)                                                              # [-0.046, 0.0004, 0.0456]
    P = wverts(so); pc = (min(p.x for p in P) + max(p.x for p in P)) / 2           # panel centre from its outline
    HALF = G.get('half', 0.0404)
    tgt = {cx[0]: pc - HALF, cx[1]: cx[1], cx[2]: pc + HALF}
    moved = {}
    for x, objs in cols.items():
        dx = tgt[x] - x
        for c in objs: c.matrix_world = Matrix.Translation(EX * dx) @ c.matrix_world
        moved[str(x)] = [round(dx * 1000, 2), [c.name for c in objs]]
    nl = 0; npull = 0
    for ix in islands_of(so, {'M_PedLabel'}):
        c = isl_centre(so, ix); k = min(cx, key=lambda x: abs(c.x - x)); off = c.x - k
        sh = tgt[k] - k
        if abs(off) > 0.008: sh += -math.copysign(PULL, off); npull += 1
        vs = {v for f in ix for v in me.polygons[f].vertices}
        for v in vs: me.vertices[v].co = mi @ ((mw @ me.vertices[v].co) + EX * sh)
        nl += 1
    me.update()
    R_['sel'] = dict(panel_centre_mm=round(pc * 1000, 2), cols_mm=[round(x * 1000, 1) for x in cx], new_cols_mm=[round(tgt[x] * 1000, 1) for x in cx],
                     moved=moved, label_islands=nl, pulled=npull)
# ---------------------------------------------------------------------------------------------------------------------------- txt
if 'txt' in DO:
    # the author: 'I don't want to go smaller on any text so if it's too big you can leave it if it's too small enlarge it'.  UHQ (camera A4,
    # render through the same camera): the audio-panel legends have the same letter height but are 10-20 % wider in the photo
    # (SPEAKER, HEADPHONE, the NAV / ADF row) -> each legend word is widened about its centre (height kept), up to K, less where a
    # neighbour on the same row (another word, a bracket line) would come closer than 0.5 mm.  The select-panel labels match
    # the photo within the measurement error and stay as they are.
    K = A_.get('txt_k', 1.15); rep = {}
    for nm in A_.get('txt_objects', ['CKPT_PED_AUDIO_L', 'CKPT_PED_AUDIO_R']):
        o = D.objects[nm]; me = own(o); mw = o.matrix_world; mi = mw.inverted()
        isl = []
        for ix in islands_of(o, {'M_PedLabel'}):
            vs = sorted({v for f in ix for v in me.polygons[f].vertices}); P = [mw @ me.vertices[v].co for v in vs]
            u0, u1 = min(p.x for p in P), max(p.x for p in P); v0, v1 = min(p.dot(EY) for p in P), max(p.dot(EY) for p in P)
            w, h = u1 - u0, v1 - v0
            line = not (0.0008 <= h <= 0.0035) or w > 0.02                           # bracket lines, MIC-key outlines, ticks: obstacles, not text
            isl.append(dict(vs=vs, b=[u0, u1, v0, v1], line=line))
        glyphs = sorted([i for i in isl if not i['line']], key=lambda i: i['b'][0]); words = []
        for g in glyphs:
            for wd in words:
                b = wd['b']; gb = g['b']
                if min(b[3], gb[3]) - max(b[2], gb[2]) > 0.3 * min(b[3] - b[2], gb[3] - gb[2]) and gb[0] - b[1] < 0.0014:
                    wd['b'] = [min(b[0], gb[0]), max(b[1], gb[1]), min(b[2], gb[2]), max(b[3], gb[3])]; wd['g'].append(g); break
            else: words.append(dict(b=list(g['b']), g=[g]))
        others = [i['b'] for i in isl if i['line']]
        ks = []
        for wd in words:
            u0, u1, v0, v1 = wd['b']; uc = (u0 + u1) / 2; hw = (u1 - u0) / 2
            if v1 - v0 < 0.0012 or hw < 1e-4: continue
            if len(wd['g']) >= 9 and v1 - v0 < 0.0022: continue                        # the Honeywell logo stays as it is
            k = K
            for ob in others + [w2['b'] for w2 in words if w2 is not wd]:
                if min(v1, ob[3]) - max(v0, ob[2]) <= 0: continue                 # not on this row
                if ob[0] >= u1: k = min(k, (ob[0] - 0.0005 - uc) / hw)
                elif ob[1] <= u0: k = min(k, (uc - ob[1] - 0.0005) / hw)
            k = max(1.0, k)
            if k <= 1.0001: ks.append((round(uc * 1000, 1), round(v0 * 1000, 1), len(wd['g']), 1.0)); continue
            for g in wd['g']:
                for v in g['vs']:
                    p = mw @ me.vertices[v].co; me.vertices[v].co = mi @ (p + EX * ((p.x - uc) * (k - 1)))
            ks.append((round(uc * 1000, 1), round(v0 * 1000, 1), len(wd['g']), round(k, 3)))
        me.update()
        rep[nm] = dict(words=len(words), lines=len(others), widened=sum(1 for q in ks if q[3] > 1.0), k=ks)
    R_['txt'] = rep
R_['ok'] = True
RESULT = R_
