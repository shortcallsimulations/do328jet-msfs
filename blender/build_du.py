# DO328JET - Honeywell DU-870 display units v4 (2026-10-16): the display unit and its key strip as two separate units, high detail.
# Replaces the v3 bezel of build_mainpanel.py section 2 (CKPT_DU_<n>_Bezel + KEY0..5 / _Leg / _Ticks / _KNOB); the CRT faceplates
# CKPT_DU_<n>_Screen and cover glasses _Glass are unchanged.  Runs on its own in the open session (review mode, below) and is meant to be
# exec()d by build_mainpanel.py later (du_build(nm, W, coll, made)).
# the author: 'you can see that the screen is a separate unit from the 7 buttons and knob.  I'd like you to model this in the highest detail
# possible again with screw placement etc.  I'd also like you to verify the sizes with our other reference pics one more time.'
# References (REFERENCE ONLY, never packaged): the UHQ cockpit photo rectified at each bezel plane (photosolve/uhq2/du_*.png, 4 px/mm),
# the author's wide / blue cockpit photos (strip circled), the DU-870 core listing photo (the core: bezel + photocell bottom right, connector
# bay below = where the strip sits), Citation X / X-Plane renders of the same Primus 2000 units (visual layout only).
# Size check (2026-10-16, rectified UHQ): units 174.3 / 175.0 / 173.3 mm wide (EICAS / MFD L / MFD R; model 173.5), aperture edges within
# 1 mm of the model (154.9 wide), '<' + 5 keys at -60.2 / -39.9 / -20.5 / -0.9 / 17.9 / 37.4 mm on the EICAS (pitch 19.3; model 19.2),
# tick marks 15.25 mm above the key row (model 15.0), knob 13.8 mm across 3.6 mm below the key row, screws at the strip ends, photocell
# at (77, -79): the v3 layout stands; what changes is the construction:
#   * display unit (core): the bezel down to 2 mm under the aperture in the middle, 'ears' down to the strip seam at both ends (photocell
#     on the right ear, as the core photo), 'Honeywell' top left, aperture reveal + black mask as v3
#   * key strip: separate plate under it (0.5 mm seams), its top is a sloped ledge (25 deg, facing the screen) under the core's middle
#     with the lit tick marks, 6 fins between / beside the 5 keys, '<' key, keys 13.6 x 10.4 mm (v3 16.8 x 12.4 was oversize) with lit
#     bars, menu knob in a collar, two cross-head screws at the strip ends - v4b: sunk in U notches open to the side edges (heads on a
#     dark rail below the face, as the CDU; the author: 'the screws are sunken similar to the CDU').  PFDs: the same core + a blank strip (flat tab, screws only).
# Sizes ESTIMATED +-0.5 mm beyond the measured ones.  Node names / props as v3 (make_cfg du_components, msfs_export ILT).
import bpy, bmesh, math
from mathutils import Vector, Matrix
from mathutils.geometry import tessellate_polygon
SCR = r"C:\dev\do328jet\blender"
if 'Acc' not in globals():
    exec(open(SCR+r"\eng_lib.py", encoding="utf-8").read())
    exec(open(SCR+r"\ctl_lib.py", encoding="utf-8").read())
    exec(open(SCR+r"\legend_lib.py", encoding="utf-8").read())
if 'MP' not in globals():
    MP = {}; exec(open(SCR+r"\mainpanel_geom.py", encoding="utf-8").read(), MP)
PALETTE.update({'M_DU_Face': (0.042, 0.044, 0.048, 1), 'M_DU_Strip': (0.026, 0.027, 0.030, 1), 'M_DU_Mask': (0.01, 0.01, 0.012, 1),
                'M_DU_Key': (0.034, 0.034, 0.037, 1), 'M_DU_Logo': (0.55, 0.56, 0.58, 1), 'M_DU_Tick': (0.85, 0.85, 0.85, 1),
                'M_DU_KeyLeg': (0.80, 0.80, 0.78, 1), 'M_DU_Cell': (0.30, 0.32, 0.34, 1), 'M_GP_Screw': (0.35, 0.36, 0.38, 1)})
DU4 = dict(
    SEAM=0.5, Y_RIM=-78.0, Y_SEAM=-84.5, X_LEDGE=62.75, LEDGE_D=3.0,     # core middle bottom / strip seam / ledge ends / ledge depth (mm)
    KEY=(13.6, 10.4, 1.4), KEY0=(13.6, 11.6, 1.6), KEY_H=2.6, BAR=(1.7, 5.6),
    FIN=(1.6, -80.0, -103.0, 2.0), TICK=(1.0, -79.4, -83.6),
    KNOB_COLLAR=(8.2, 7.0, 0.8), KNOB_R=6.6, KNOB_H=8.5,
    SCREW_X=81.2, SCREW_Y=-96.5, SCREW_R=2.6, NOTCH_R=3.7, NOTCH_D=2.3, SCREW_DEG={'PFD_L': (35.0, -20.0), 'MFD_L': (-62.0, 12.0), 'EICAS': (8.0, 51.0),
                                                       'MFD_R': (77.0, -33.0), 'PFD_R': (-14.0, 66.0)},
    CELL=(77.6, -80.6))

class _IM:
    """indexed mesh in local mm with explicitly oriented faces (strips: CCW loops, outer walls bottom -> top, hole walls top -> bottom;
    fills turned to the wanted side) - the body is built without recalc_face_normals"""
    def __init__(s): s.V = []; s.F = []; s.M = []; s.S = []
    def ring(s, loop, z):
        i0 = len(s.V); s.V += [(x, y, z) for x, y in loop]; return list(range(i0, i0+len(loop)))
    def ringz(s, loop, zf):
        i0 = len(s.V); s.V += [(x, y, zf(x, y)) for x, y in loop]; return list(range(i0, i0+len(loop)))
    def strip(s, A, B, m, smooth=False):
        n = len(A)
        for k in range(n): s.F.append((A[k], A[(k+1) % n], B[(k+1) % n], B[k])); s.M.append(m); s.S.append(smooth)
    def fill(s, rings, m, up=True):
        flat = [i for r in rings for i in r]
        for t in tessellate_polygon([[s.V[i] for i in r] for r in rings]):
            f = [flat[k] for k in t]; a, b, c = (Vector(s.V[i]) for i in f)
            if ((b-a).cross(c-a).z > 0) != up: f.reverse()
            s.F.append(tuple(f)); s.M.append(m); s.S.append(False)
    def quad(s, P, m, smooth=False):
        i0 = len(s.V); s.V += [tuple(p) for p in P]; s.F.append(tuple(range(i0, i0+len(P)))); s.M.append(m); s.S.append(smooth)
    def into(s, mb, W):
        o = len(mb.v); mb.v += [tuple(W @ Vector((x*mm, y*mm, z*mm))) for x, y, z in s.V]
        mb.f += [tuple(i+o for i in f) for f in s.F]; mb.m += s.M; mb.s += s.S

def _build(mb, name, coll, W, recalc=True):
    o = mb.build(name, coll, frame=W, recalc=recalc, sharp=40); me = o.data
    me.polygons.foreach_set('use_smooth', mb.s); me.update(); return o      # Blender 4.1+: set_sharp_from_angle clears sharp_face
def _slab(im, loop, z_back, z_front, bev, m_front, m_side, zf=None):
    """closed slab over a CCW loop: back fill, side walls, rounded front edge (quarter round, 3 steps), front fill (flat at z_front or
    following zf(x, y) for a sloped front).  Returns the front ring."""
    f = zf or (lambda x, y: z_front)
    r0 = im.ring(loop, z_back); r1 = im.ringz(loop, lambda x, y: f(x, y)-bev); prev = r1
    im.fill([r0], m_side, up=False); im.strip(r0, r1, m_side)
    for k in (1, 2, 3):
        t = math.pi/2*k/3; lk = offset(loop, -bev*(1-math.cos(t)))
        rk = im.ringz(lk, lambda x, y, t=t: f(x, y)-bev+bev*math.sin(t)); im.strip(prev, rk, m_front, True); prev = rk
    return prev
def _rr(x0, x1, y0, y1, r, n=4):
    return [(x+(x0+x1)/2, y+(y0+y1)/2) for x, y in rr_loop((x1-x0)/2, (y1-y0)/2, r, n)]

def du_build(nm, W, coll, made=None, reg_dz=None, C=DU4):
    """build CKPT_DU_<nm>_Bezel (core + key strip, static) and its parts with frame W (bezel centre on the panel face, X right, Y up,
    Z out).  Returns the body object."""
    made = made if made is not None else []
    BW, BH = MP['BW'], MP['BH']; DPm = MP['DU_PROUD']*1000; apw, aph, apy, apr = MP['DU_AP']
    X, YT = BW*500, BH*500; YB = -YT; APW, APH, APY, APR = apw*1000/2, aph*1000/2, apy*1000, apr*1000
    plain = nm in MP.get('DU_PFD_PLAIN', ()); BODY = 'CKPT_DU_%s_Bezel' % nm
    g = C['SEAM']/2; yr, ys, xl, LD = C['Y_RIM'], C['Y_SEAM'], C['X_LEDGE'], C['LEDGE_D']
    body = MB(); acc = Acc(W, body); parts = []
    def P_(name, Wp, parent=None, **props):
        p = {'name': name, 'W': Wp, 'parent': parent, 'props': props, 'mb': MB()}; parts.append(p); return Acc(Wp, p['mb'])
    # ---- 1. display unit (core): notched outline, aperture reveal + black mask (v3 profile), one solid
    P = [(X, ys+g), (X, YT), (-X, YT), (-X, ys+g), (-xl+g, ys+g), (-xl+g, yr-g), (xl-g, yr-g), (xl-g, ys+g)]
    core = round_path(P, [1.0, 6.0, 6.0, 1.0, 0.8, 1.2, 1.2, 0.8], 6)
    im = _IM(); front = _slab(im, core, -40.0, DPm, 1.0, 'M_DU_Face', 'M_DU_Face')
    NA = 8; ap = [(x, y+APY) for x, y in rr_loop(APW, APH, APR, NA)]; ap_i = [(x, y+APY) for x, y in rr_loop(APW-2.5, APH-2.5, APR-2.0, NA)]
    sw, sh = MP['DU_SCR']; mk = [(x, y+APY) for x, y in rr_loop(sw*500-3.0, sh*500-3.0, 4.0, NA)]
    a0 = im.ring(ap, DPm); a1 = im.ring(ap_i, DPm-2.0); a2 = im.ring(ap_i, DPm-8.5); a3 = im.ring(mk, DPm-8.5)
    im.strip(a0, a1, 'M_DU_Face', True); im.strip(a1, a2, 'M_DU_Mask'); im.strip(a2, a3, 'M_DU_Mask')
    im.fill([front, a0], 'M_DU_Face')
    # ---- 2. key strip: plate (seam 0.5 mm under the core's ears) + the ledge tab under the core's middle (sloped front for the
    #         tick marks on the MFDs / EICAS, flat on the PFDs)
    # v4b (the author on the v4 sheet: 'the screws are sunken similar to the CDU'): U notches open to the side edges round the two screws
    rn, sy_ = C['NOTCH_R'], C['SCREW_Y']; sxs = X-C['SCREW_X']
    def _notch(side):
        xs = side*(X-sxs); pts = []
        if side > 0:
            pts.append(((X, sy_-rn), 0.8))
            pts += [((xs+rn*math.cos(math.radians(-90-180*k/12)), sy_+rn*math.sin(math.radians(-90-180*k/12))), 0.0) for k in range(13)]
            pts.append(((X, sy_+rn), 0.8))
        else:
            pts.append(((-X, sy_+rn), 0.8))
            pts += [((xs+rn*math.cos(math.radians(90-180*k/12)), sy_+rn*math.sin(math.radians(90-180*k/12))), 0.0) for k in range(13)]
            pts.append(((-X, sy_-rn), 0.8))
        return pts
    SP = [((X, YB), 6.0)]+_notch(1)+[((X, ys-g), 1.0), ((-X, ys-g), 1.0)]+_notch(-1)+[((-X, YB), 6.0)]
    strip = round_path([p_ for p_, r_ in SP], [r_ for p_, r_ in SP], 6)
    sf = _slab(im, strip, -40.0, DPm, 0.8, 'M_DU_Face', 'M_DU_Face'); im.fill([sf], 'M_DU_Face')
    tab = _rr(-xl, xl, ys-g, yr-g-g, 0.6, 3)                               # 0.5 mm under the core's middle, ends 0.5 mm from its ears
    if plain: zf = lambda x, y: DPm
    else: zf = lambda x, y: DPm-LD*max(0.0, min(1.0, (y-(ys-g))/((yr-2*g)-(ys-g))))
    tf = _slab(im, tab, -40.0, DPm, 0.3, 'M_DU_Strip', 'M_DU_Strip', zf=zf); im.fill([tf], 'M_DU_Strip')
    im.into(body, W)
    # ---- 3. details on the units: photocell (core, right ear), logo, screws (strip ends, cross heads, each at its own angle)
    cx, cy = C['CELL']; acc.add(lathe([(DPm-0.5, 0), (DPm-0.5, 2.6), (DPm+0.3, 2.6), (DPm+0.45, 2.1), (DPm+0.3, 1.6), (DPm+0.2, 0)], 24, c=(cx, cy), mat='M_DU_Cell'), True)
    acc.add(lathe([(DPm+0.15, 0), (DPm+0.15, 1.55), (DPm+0.45, 1.3), (DPm+0.55, 0)], 16, c=(cx, cy), mat='M_DU_Mask'), True)
    lx, ly, lc = MP['DU_LOGO_MM']; acc.add(text_vfm('Honeywell', lc, lx+lc*2.6, ly, DPm+0.15, 'M_DU_Logo'))
    zr = DPm-C['NOTCH_D']                                                 # v4b: heads on a dark rail in the notch, below the face
    for sgn, deg in zip((-1, 1), C['SCREW_DEG'].get(nm, (20.0, -40.0))):
        x0_, y0_, R_ = sgn*C['SCREW_X'], C['SCREW_Y'], C['SCREW_R']
        xa, xb = sorted((sgn*X, x0_-sgn*(rn+1.0)))
        acc.add(box(xa, xb, y0_-rn-1.5, y0_+rn+1.5, -12.0, zr, 'M_DU_Mask'))
        acc.add(lathe([(zr-0.1, 0), (zr-0.1, R_), (zr+0.35, R_), (zr+0.75, 0.82*R_), (zr+0.98, 0.5*R_), (zr+1.05, 0)], 28, c=(x0_, y0_), mat='M_GP_Screw'), True)
        for a in (deg, deg+90.0):
            ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
            sl = [(-0.62*R_, -0.22), (0.62*R_, -0.22), (0.62*R_, 0.22), (-0.62*R_, 0.22)]
            sl = [(x0_+px*ca-py*sa, y0_+px*sa+py*ca) for px, py in sl]
            acc.add(loft([(sl, zr+0.55), (sl, zr+1.07)], True, True, ('M_DU_Mask',)*3))
    if not plain:
        # ---- 4. fins between / beside the 5 keys (from the ledge down past the keys), key gaps, knob collar
        kx = MP['DU_BTN_X_MM']; ky = MP['DU_BTN_Y_MM']; fw, fy0, fy1, fh = C['FIN']
        fins = [kx[1]-(kx[2]-kx[1])/2]+[(a+b)/2 for a, b in zip(kx[1:-1], kx[2:])]+[kx[-1]+(kx[-1]-kx[-2])/2]
        for x in fins:
            acc.add(prism(_rr(x-fw/2, x+fw/2, fy1, fy0, 0.6, 3), DPm-LD-0.6, DPm+fh, bev=0.35, nb=2, mats=('M_DU_Face',)*3), True)
        for i, x in enumerate(kx):
            w_, h_, r_ = C['KEY0'] if i == 0 else C['KEY']
            o_ = _rr(x-w_/2-0.6, x+w_/2+0.6, ky-h_/2-0.6, ky+h_/2+0.6, r_+0.6, 4); i_ = _rr(x-w_/2, x+w_/2, ky-h_/2, ky+h_/2, r_, 4)
            n_ = len(o_); acc.add(([(px*mm, py*mm, (DPm+0.02)*mm) for px, py in o_+i_], [(k, (k+1) % n_, n_+(k+1) % n_, n_+k) for k in range(n_)], ['M_DU_Mask']*n_))
        kxn, kyn, _kr = MP['DU_KNOB_MM']; co, ci, chh = C['KNOB_COLLAR']
        acc.add(lathe([(DPm-0.3, 0), (DPm-0.3, co), (DPm+chh-0.25, co), (DPm+chh, co-0.3), (DPm+chh, ci), (DPm+0.2, ci-0.2), (DPm+0.2, 0)], 48, c=(kxn, kyn), mat='M_DU_Strip'), True)
        # ---- 5. parts: keys (push) + legends, tick marks (lit), menu knob
        for i, x in enumerate(kx):
            w_, h_, r_ = C['KEY0'] if i == 0 else C['KEY']
            Wk = W @ T(x, ky, DPm+0.25); kn = '%s_KEY%d' % (BODY, i)
            ka = P_(kn, Wk, None, control='DU_%s_KEY%d' % (nm, i), kind='pb', part='key', motion='push: location.z -1.5 mm', rest='out (0)', msfs_node=1)
            ka.add(prism(rr_loop(w_/2, h_/2, r_, 4), -1.6, C['KEY_H'], bev=0.55, nb=3, draft=0.975, mats=('M_DU_Key',)*3), True)
            la = P_(kn+'_Leg', Wk, kn, control='DU_%s_KEY%d' % (nm, i), part='legend', legend='<' if i == 0 else 'bar', colour='W', motion='rides with its key', rest='-')
            zt = C['KEY_H']+0.03
            if i == 0:
                for (ax_, ay_), (bx_, by_) in (((2.2, 3.3), (-2.3, 0.0)), ((-2.3, 0.0), (2.2, -3.3))):
                    dx_, dy_ = bx_-ax_, by_-ay_; L_ = math.hypot(dx_, dy_); nx_, ny_ = -dy_/L_*0.55, dx_/L_*0.55
                    la.add(([((ax_+nx_)*mm, (ay_+ny_)*mm, zt*mm), ((ax_-nx_)*mm, (ay_-ny_)*mm, zt*mm), ((bx_-nx_)*mm, (by_-ny_)*mm, zt*mm), ((bx_+nx_)*mm, (by_+ny_)*mm, zt*mm)],
                            [(0, 1, 2, 3)], ['M_DU_KeyLeg']))
                la.add(_disc(0.55, -2.3, 0.0, zt, 'M_DU_KeyLeg', 12))
            else:
                bw_, bh_ = C['BAR']; la.add(box(-bw_/2, bw_/2, -bh_/2, bh_/2, C['KEY_H']-0.02, zt+0.02, 'M_DU_KeyLeg'))
        ta = P_(BODY+'_Ticks', W, None, control='DU_%s' % nm, part='tick marks', legend='lit tick marks over the 5 keys', colour='W', motion='-', rest='-')
        tw, ty0, ty1 = C['TICK']
        for x in kx[1:]:
            ta.add(([(px*mm, py*mm, (zf(px, py)+0.04)*mm) for px, py in ((x-tw/2, ty1), (x+tw/2, ty1), (x+tw/2, ty0), (x-tw/2, ty0))], [(0, 1, 2, 3)], ['M_DU_Tick']))
        Wkn = W @ T(kxn, kyn, DPm+0.25)
        kb = P_(BODY+'_KNOB', Wkn, None, control='DU_%s_KNOB' % nm, kind='knob', part='knob', motion='rotation_euler.z (+ = CCW seen from the pilots)', rest='0', msfs_node=1)
        R_ = C['KNOB_R']; H_ = C['KNOB_H']
        kb.add(lathe([(-0.3, 0), (-0.3, R_+0.4), (0.9, R_+0.4), (1.2, R_)], 48, mat='M_DU_Key'), True)
        kb.add(prism(fluted(R_, 30, 0.06, 120), 1.0, H_-0.9, bev=0.0, nb=1, draft=0.97, mats=('M_DU_Key',)*3), True)
        kb.add(lathe([(H_-1.0, 0), (H_-1.0, R_*0.97), (H_-0.4, R_*0.94), (H_-0.05, R_*0.80), (H_, 0)], 48, mat='M_DU_Key'), True)
    # ---- realise
    b = _build(body, BODY, coll, W, recalc=False); made.append(b.name)
    b["detail"] = ("Honeywell DU-870 display unit v4 (%s, 2026-10-16): display unit %.1f x %.1f mm with the aperture %.1f x %.1f mm (v3.0 re-measure) "
                   "+ separate %s key strip (%.1f mm, 0.5 mm seams; %s); photocell on the core's right ear, cross-head screws at the strip ends; "
                   "sizes re-checked on the rectified UHQ photo" % (nm, BW*1000, YT-ys, apw*1000, aph*1000, 'blank' if plain else 'line-select',
                   ys-YB, 'PFD: no keys (the author)' if plain else "'<' + 5 keys between fins, lit tick marks on the sloped ledge, menu knob"))
    if reg_dz is not None: b['reg_dz'] = reg_dz
    objs = {BODY: (b, W)}
    for p in parts:
        o = _build(p['mb'], p['name'], coll, p['W'], recalc=False)     # authored orientation (recalc flipped flat legend / tick islands)
        par, PW = objs.get(p['parent'] or BODY, (b, W)); o.parent = par; o.matrix_parent_inverse = Matrix.Identity(4); o.matrix_basis = PW.inverted() @ p['W']
        for k, v in p['props'].items(): o[k] = v
        if reg_dz is not None: o['reg_dz'] = reg_dz
        objs[p['name']] = (o, p['W']); made.append(o.name)
    return b

def _disc(r, x, y, z, m, n=24):
    V = [(x*mm, y*mm, z*mm)]+[((x+r*math.cos(2*math.pi*k/n))*mm, (y+r*math.sin(2*math.pi*k/n))*mm, z*mm) for k in range(n)]
    return V, [(0, 1+k, 1+(k+1) % n) for k in range(n)], [m]*n

# ------------------------------------------------------------------ review mode: replace the five bezels in the open session (v3 kept hidden)
if __name__ == '__main__' and globals().get('DU4_REVIEW', False):
    def _tree(o): return [o]+[d for c in o.children for d in _tree(c)]
    res = {}
    keep = bpy.data.collections.get('_DU_v3_review') or bpy.data.collections.new('_DU_v3_review')
    if keep.name not in bpy.context.scene.collection.children: bpy.context.scene.collection.children.link(keep)
    for nm in MP['DU_U']:
        old = bpy.data.objects.get('CKPT_DU_%s_Bezel' % nm)
        if old is None: continue
        W0 = old.matrix_world.copy(); rdz = old.get('reg_dz'); cl = old.users_collection[0]
        if old.get('du_v4'):
            for o in reversed(_tree(old)):
                me_ = o.data if o.type == 'MESH' else None; bpy.data.objects.remove(o, do_unlink=True)
                if me_ is not None and me_.users == 0: bpy.data.meshes.remove(me_)
        else:
            for o in _tree(old):
                for c in list(o.users_collection): c.objects.unlink(o)
                keep.objects.link(o); o.name = o.name+'.v3'; o.hide_render = True; o.hide_set(True)
                if o.data is not None and o.data.users == 1: o.data.name = o.data.name+'.v3'
        b = du_build(nm, W0, cl, reg_dz=rdz); b['du_v4'] = 1; res[nm] = len(_tree(b))
    result = res
