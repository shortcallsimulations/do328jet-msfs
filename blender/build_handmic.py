# DO328JET - hand microphones out of their bays, clipped into side-wall holders, coiled cords (v3.0 final panel pass, 2026-10-09).
# Pipeline step 14k: after build_mainpanel.py (reads CKPT_WingLower_<s>['jack'] = the cord socket in the mic bay) and console_lower.py.
# the author: "In the pic I sent you for the seats I like how the hand mics are out of their bay and clipped into the holder. Let's recreate that"
# (the Spokesman photo: black hand mic hanging head-up in a clip with light-grey spring wings on the side lining just under the window
# sill, coiled cord down to the mic bay in the AIRFLOW face under the wing).  Both sides (mic bays under both wings in the tan / navy photos,
# an empty clip on each sill in the author's blue wide photo).  cockpit2_geom HAND_MIC2; sizes ESTIMATED from the photos (mic head ~38 mm).
# Objects per side s = L / R (INT_Cockpit, static):
#   CKPT_MicHolder_<s>   wall plate + black clip body + two light-grey spring wings round the mic body
#   CKPT_HandMic_<s>     the mic: head with a light face disc in a dark grille rim, tapered black body, press-to-talk bar, strain relief
#   CKPT_MicCord_<s>     coiled cord (helix round a sagging path) from the mic's tail to the bay socket, straight ends
# The v2 CKPT_HandMic_R (build_cockpit2.py, RH only, box + spring cord) is deleted.
import bpy, bmesh, math
from mathutils import Vector, Matrix
SCR = r"C:\dev\do328jet\blender"
exec(open(SCR+r"\eng_lib.py", encoding="utf-8").read())
exec(open(SCR+r"\ctl_lib.py", encoding="utf-8").read())
G2 = {}; exec(open(SCR+r"\cockpit2_geom.py", encoding="utf-8").read(), G2)
HM = G2['HAND_MIC2']; REG = 0.115
# v0.59h (the author, Spokesman RH photo: "This is where the hand mic holder is on the other side though. Those should by symmetrical"): both
# sides at the same spot, HAND_MIC2 y / zf = FINAL (registered) WL of the clip centre just under the glareshield ear.  The wall is sampled
# at that final height and the mic group built REG lower (it is SHIFT-registered +REG).  Before, both sides sampled the wall at the
# panel-frame height (WL 2.640) and were then lifted 0.115 to where the lining leans ~8 cm further in: the clips sat behind the lining with
# only the mic's tail showing.  LH: on the inboard wall panel CKPT_SidePanel_L (build_lhpanel) - 40 mm further in than the RH lining.
PALETTE.update({'M_MIC_Body': (0.018, 0.018, 0.02, 1), 'M_MIC_Face': (0.80, 0.78, 0.72, 1), 'M_MIC_Grille': (0.06, 0.06, 0.065, 1),
                'M_MIC_ClipWing': (0.68, 0.70, 0.72, 1), 'M_MIC_Cord': (0.012, 0.012, 0.014, 1)})
for k in ('M_MIC_Body', 'M_MIC_Face', 'M_MIC_Grille', 'M_MIC_ClipWing', 'M_MIC_Cord'):
    m = mat(k); m.diffuse_color = PALETTE[k]; m.roughness = 0.45 if k != 'M_MIC_ClipWing' else 0.6
C_CK = bpy.data.collections["INT_Cockpit"]
def kill(n):
    o = bpy.data.objects.get(n)
    if o:
        me = o.data if o.type == 'MESH' else None; bpy.data.objects.remove(o, do_unlink=True)
        if me and me.users == 0: bpy.data.meshes.remove(me)
for n in ('CKPT_HandMic_R', 'CKPT_HandMic_L', 'CKPT_MicHolder_L', 'CKPT_MicHolder_R', 'CKPT_MicCord_L', 'CKPT_MicCord_R'): kill(n)
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get(); scn = bpy.context.scene
def wall(sg, y, z, panel=False):
    # v3.1 (2026-10-11): the v7.2 glareshield ears reach the wall ray in the panel frame - step through anything that is not the lining
    # v0.59g: panel=True also stops on the LH wall panel CKPT_SidePanel_L
    o = Vector((sg*0.6, y, z)); d = Vector((sg, 0.0, 0.0)); left = 0.8
    for _ in range(16):
        h, loc, n, fi, ob, M = scn.ray_cast(dg, o, d, distance=left)
        if not h: return None
        if ob.name.startswith(('CKPT_Liner', 'CKPT_Reveal_SideWin')) or (panel and ob.name == ('CKPT_SidePanel_L' if sg > 0 else 'CKPT_SidePanel_R')):   # v0.59h-2: + the window frame; v0.61 RH panel
            if n.x*sg > 0: n = -n
            return loc, n.normalized()
        step = (loc-o).length+1e-4; left -= step; o = loc+d*1e-4
        if left <= 0: return None
    return None
def frame(o, X, Y, Z):
    M = Matrix(((X.x, Y.x, Z.x, 0), (X.y, Y.y, Z.y, 0), (X.z, Y.z, Z.z, 0), (0, 0, 0, 1))); M.translation = o; return M
def arc_band(r_in, r_out, a0, a1, y0, y1, n=12):
    """partial cylindrical shell round local Y (mm), angle from +Z towards +X"""
    V = []; F = []
    for k in range(n+1):
        a = math.radians(a0+(a1-a0)*k/n)
        for r in (r_in, r_out):
            for y in (y0, y1): V.append((r*math.sin(a)*mm, y*mm, r*math.cos(a)*mm))
    for k in range(n):
        i, j = 4*k, 4*(k+1)
        F += [(i+2, j+2, j+3, i+3), (i, i+1, j+1, j), (i, j, j+2, i+2), (i+1, i+3, j+3, j+1)]
    F += [(0, 2, 3, 1), (4*n, 4*n+1, 4*n+3, 4*n+2)]
    return V, F
def rmf(P):
    """rotation-minimising frames along a polyline"""
    m = len(P); T = []
    for i in range(m):
        d = P[min(i+1, m-1)]-P[max(i-1, 0)]; T.append(d.normalized())
    up = Vector((0, 0, 1)) if abs(T[0].z) < 0.9 else Vector((1, 0, 0))
    N = (up-T[0]*up.dot(T[0])).normalized(); out = []
    for i in range(m):
        if i > 0:
            N = (N-T[i]*N.dot(T[i])).normalized()
        out.append((T[i], N, T[i].cross(N).normalized()))
    return out
OUT = {}
for sg, tag in ((1, 'L'), (-1, 'R')):
    onpanel = bpy.data.objects.get('CKPT_SidePanel_'+tag) is not None     # v0.61: RH wall panel too (build_lhpanel SIDE='R')
    hit = wall(sg, HM['y'], HM['zf'], panel=onpanel)                  # the wall at the FINAL height
    if hit is None: OUT[tag] = 'no wall hit'; continue
    Pw, nw = hit
    Pw = Pw-Vector((0.0, 0.0, REG))                                   # the mic group is registered (SHIFT +REG): build it REG lower
    nh = Vector((nw.x, nw.y, 0.0)).normalized()                       # horizontal out-of-wall direction (inboard / aft)
    # mic axis: head-up, half-way between vertical and the lining (which leans in ~25 deg) - the clip is screwed to the lining; Z = out of
    # the lining perpendicular to the mic, Y = along the mic (up), X = Y x Z
    up = Vector((0, 0, 1)); tw = (up-nw*up.dot(nw)).normalized(); ax = (up*0.45+tw*0.55).normalized()
    Zc = (nw-ax*nw.dot(ax)).normalized(); Yc = ax; Xc = Yc.cross(Zc).normalized()
    Wc = frame(Pw, Xc, Yc, Zc)                                           # holder frame on the wall: Z out of the wall, Y along the mic
    # ---- holder: wall plate, black clip body out to the mic, light-grey spring wings round the mic body
    hb = MB(); ha = Acc(Wc, hb); co = HM['clip_off']; br1 = HM['body_r1']; cw, ch = HM['clip_w'], HM['clip_h']
    ha.add(prism(rr_loop(cw/2*0.85, ch/2, 4.0, 4), -6.0, 3.0, bev=1.2, nb=2, mats=('M_MIC_Body',)*3), True)            # wall plate (6 mm into the wall)
    ha.add(prism(rr_loop(9.0, ch/2-4.0, 3.0, 3), 2.5, co-br1+1.5, bev=1.0, nb=1, mats=('M_MIC_Body',)*3), True)        # clip body / stand-off
    rin = br1-0.6                                                         # the body is ~15 mm at the clip (tapers below)
    for a0, a1 in ((-178.0, -38.0), (38.0, 178.0)):
        V, F = arc_band(rin+0.8, rin+3.4, a0, a1, -ch/2+6.0, ch/2-4.0, 14)
        ha.add(([(x, y, z+co*mm) for x, y, z in V], F, ['M_MIC_ClipWing']*len(F)), True)
    V, F = arc_band(rin+0.6, rin+4.2, 150.0, 210.0, -ch/2+3.0, ch/2-2.0, 6)                                              # black back of the cradle
    ha.add(([(x, y, z+co*mm) for x, y, z in V], F, ['M_MIC_Body']*len(F)), True)
    ob = hb.build("CKPT_MicHolder_"+tag, [C_CK][0], frame=Wc, sharp=40)
    ob["detail"] = ("Hand-mic holder (v3.0 / v0.59h, Spokesman photo + the author: 'on the window frame right behind the pillar'): black clip on a "
                    "wall plate, light-grey spring wings round the mic body, %0.f mm off the wall at the side window frame's forward-lower corner, "
                    "just aft of the glareshield end (STA %.3f, WL %.3f registered), same spot both sides - sizes ESTIMATED"
                    % (co, HM['y'], HM['zf']))
    # ---- mic: axis = local Y of Wm (origin on the axis at the clip centre)
    Pm = Pw+Zc*(co*mm); Wm = frame(Pm, Xc, Yc, Zc)
    mb = MB(); ma = Acc(Wm, mb); hr, hl = HM['head_r'], HM['head_len']; bl, br2 = HM['body_len'], HM['body_r2']; fr = HM['face_r']
    y_h0 = ch/2-2.0                                                       # head sits just above the clip
    def lat(prof, n, mt):                                                 # lathe round local Y: prof [(y, r)]
        V, F, M = lathe([(y, r) for y, r in prof], n, mat=mt)
        return ([(x, z, y) for x, y, z in V], [tuple(reversed(f)) for f in F], M)     # lathe axis Z -> Y (swap keeps it closed)
    ma.add(lat([(y_h0-bl, 0.0), (y_h0-bl, br2), (y_h0-6.0, br1), (y_h0, br1+0.5), (y_h0+2.0, hr-1.0), (y_h0+hl-4.0, hr), (y_h0+hl-1.0, hr-0.6),
                (y_h0+hl, hr-2.2), (y_h0+hl, 0.0)], 32, 'M_MIC_Body'), True)                                          # body + head shell
    ma.add(lat([(y_h0+hl-0.4, 0.0), (y_h0+hl-0.4, hr-2.0), (y_h0+hl+0.6, hr-2.0), (y_h0+hl+0.6, 0.0)], 32, 'M_MIC_Grille'), True)  # grille rim
    ma.add(lat([(y_h0+hl+0.3, 0.0), (y_h0+hl+0.3, fr), (y_h0+hl+1.6, fr-0.8), (y_h0+hl+2.0, 0.0)], 28, 'M_MIC_Face'), True)        # light face disc
    ma.add(lat([(y_h0-bl-14.0, 0.0), (y_h0-bl-14.0, 3.0), (y_h0-bl-6.0, 4.0), (y_h0-bl+0.5, br2-2.0), (y_h0-bl+0.5, 0.0)], 16, 'M_MIC_Body'), True)  # strain relief
    # press-to-talk bar on the side facing the cabin (+Z)
    pv = [(x, y, z+(br1-1.0)*mm) for x, y, z in box(-5.5, 5.5, y_h0-38.0, y_h0-16.0, 0.0, 3.2, 'M_MIC_Grille', r=2.0)[0]]
    pf = box(-5.5, 5.5, y_h0-38.0, y_h0-16.0, 0.0, 3.2, 'M_MIC_Grille', r=2.0)
    ma.add((pv, pf[1], pf[2]), True)
    ob = mb.build("CKPT_HandMic_"+tag, C_CK, frame=Wm, sharp=40)
    ob["detail"] = ("Hand microphone (v3.0, Spokesman / tan photos): out of its bay, hanging head-up in the side-wall clip - head %.0f mm with a "
                    "light face disc in a grille rim, tapered black body, press-to-talk bar, strain relief; coiled cord CKPT_MicCord_%s - ESTIMATED" % (2*hr, tag))
    tail = Wm @ Vector((0.0, (y_h0-bl-14.0)*mm, 0.0))
    # ---- coiled cord: socket in the bay -> out of the bay -> coil (sagging, bulging aft) -> straight run up into the mic tail
    wl = bpy.data.objects.get('CKPT_WingLower_'+tag)
    J = Vector(wl['jack']) if (wl and 'jack' in wl.keys()) else Vector((sg*0.90, 3.19, 2.33))
    B = J+Vector((0.0, 0.045, 0.004)); D = tail-ax*0.028
    mid = (B+D)/2+Vector((0.0, 0.055, -0.075))+Vector((-sg*0.012, 0, 0))
    NS = 400; path = []
    for k in range(NS+1):
        t = k/NS; path.append((1-t)**2*B+2*(1-t)*t*mid+t**2*D)
    fr_ = rmf(path); turns = HM['turns']; cr = HM['coil_r']*mm; helix = []
    for k, (p, (Tt, N, Bn)) in enumerate(zip(path, fr_)):
        ph = 2*math.pi*turns*k/NS; helix.append(p+cr*(math.cos(ph)*N+math.sin(ph)*Bn))
    # straight lead-in / lead-out joined to the helix ends
    lead0 = [J+(B-J)*(i/6) for i in range(6)]; lead1 = [D+(tail-D)*(i/6) for i in range(1, 7)]
    pts = lead0+[B.lerp(helix[0], 0.5)]+helix+[D.lerp(helix[-1], 0.5)]+lead1
    v_, f_ = tube(pts, HM['cord_r']*mm, n=6, smooth=False, caps=True)
    cm = MB(); cm.add(v_, f_, 'M_MIC_Cord', smooth=True)
    ob = cm.build("CKPT_MicCord_"+tag, C_CK, sharp=0)
    ob["detail"] = ("Coiled hand-mic cord (v3.0): %d turns, coil %.1f mm, from the socket in the mic bay (CKPT_WingLower_%s) to the mic's tail, "
                    "sagging and bulging aft as in the Spokesman photo - ESTIMATED" % (turns, 2*HM['coil_r'], tag))
    # clearances: mic / holder vs lining (ray from the mic axis towards the wall), cord lowest point vs the console top
    gap_head = None
    for yy in (y_h0+hl, y_h0):
        p_ = Wm @ Vector((0.0, yy*mm, 0.0)); h = scn.ray_cast(dg, p_, -Zc, distance=0.2)
        if h[0]: gap_head = round((h[1]-p_).length*1000-hr, 1) if gap_head is None else min(gap_head, round((h[1]-p_).length*1000-hr, 1))
    OUT[tag] = dict(wall=[round(c, 4) for c in Pw], normal=[round(c, 3) for c in nw], mic_axis=[round(c, 4) for c in Pm], tail=[round(c, 4) for c in tail],
                    jack=[round(c, 4) for c in J], cord_len_m=round(sum((b-a).length for a, b in zip(path[:-1], path[1:])), 3),
                    cord_low_z=round(min(p.z for p in pts), 4), head_wall_gap_mm=gap_head, cord_faces=len(f_))
bpy.ops.wm.save_mainfile()
result = OUT
