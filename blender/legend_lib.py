# DO328JET - switch-light / annunciator legend artwork as flat geometry (systems pass 1, 2026-10-07).
# exec() AFTER ctl_lib.py (needs mm).  Local coordinates in mm (the cap / lens frame), output metres, faces facing +Z.
# Lettering: Arial Bold (closest system font to the Helvetica-bold switch-light legends in the colour handout), converted
# from a Blender text curve; boxes, bars and flow bars as plain quads.  Layout per element role (oh_sys.legend_spec):
#   upper     text, cap 2.5 mm, centred 3.35 mm above the cap centre          (FAIL, AVAIL ...)
#   lower     text, cap 2.4 mm, 3.35 mm below                                  (ICE, FAIL on annunciators)
#   lower_box text cap 2.3 mm in a 10.4 x 4.5 mm outline box (0.42 mm line)    (OFF, ON ...)
#   full      one line cap 2.6 mm, or two lines cap 2.4 mm when it does not fit (CALL, ALT / BRK ...)
#   fb_h/fb_v flow bar: 10.4 x 1.6 mm bar over a 1.6 x 6.2 mm stem              (TIE)
#   bar/off_v vertical 1.6 x 10.4 mm bar + vertical O-F-F in a 4.4 x 12.0 mm box (NON-ESS); mirror swaps the sides
# All sizes scaled from the colour handout overhead page (lens 16.3 x 15.1 mm).  ESTIMATED to +-0.3 mm.
import bpy, math, os
LEG_FONT = r"C:\Windows\Fonts\arialbd.ttf"
# v0.64 (the author, overhead OXY / ECS + ELECTRIC close-ups): the real silk-screen is a DIN face (D-DIN, Datto, SIL Open Font License,
# from C:\dev\do328jet\fonts, any sub-folder): measured on the rectified photos the label widths are D-DIN (DIN 1451 Mittelschrift)
# compressed ~9 % (stroke 0.52 mm at 4.0 mm cap), titles D-DIN Bold on the OXY / ECS panel.  Builders opt in with leg_face('din');
# the default stays Arial Bold, so the glareshield / main panel / pedestal builders are unchanged.
FONT_DIR = r"C:\dev\do328jet\fonts"
FACE_FILES = {'din': ('d-din',), 'dinb': ('d-din-bold',), 'dinc': ('d-dincondensed',), 'dincb': ('d-dincondensed-bold',)}
_FACE = {'cur': 'arial'}; LEG_FONT_USED = {}
def _find_face(face):
    best = None; stems = FACE_FILES.get(face, ())
    if os.path.isdir(FONT_DIR):
        for root, _d, files in os.walk(FONT_DIR):
            for fn in sorted(files):
                st, ext = os.path.splitext(fn.lower())
                if st in stems and ext in ('.ttf', '.otf') and (best is None or ext == '.ttf'): best = os.path.join(root, fn)   # .ttf first
    return best
def _face_path(face):
    p = _find_face(face) if face in FACE_FILES else None
    if face in FACE_FILES and p is None:                            # stand-in until the D-DIN files are in the folder
        p = r"C:\Windows\Fonts\bahnschrift.ttf" if os.path.exists(r"C:\Windows\Fonts\bahnschrift.ttf") else LEG_FONT
    return p or LEG_FONT
def leg_face(face):
    """select the lettering face for the following text_vfm / legend_vfm calls: 'arial' | 'din' | 'dinb'"""
    _FACE['cur'] = face or 'arial'
_GL = {}
def _font(face=None):
    face = face or _FACE['cur']
    if face == 'arial':
        nm, path = 'LEG_ArialBold', LEG_FONT
    else:
        path = _face_path(face); nm = 'LEG_' + os.path.splitext(os.path.basename(path))[0]
    f = bpy.data.fonts.get(nm)
    if f is None:
        try:
            f = bpy.data.fonts.load(path); f.name = nm
        except Exception:
            f = None                                   # Blender's built-in font as a fallback
    LEG_FONT_USED[face] = nm if f else 'Bfont'
    return f
def _glyphs(txt, emb=0.0, face=None, sp=1.0):
    """unit-size text mesh: (V2, F, (x0, x1, y0, y1)); emb > 0 emboldens the outline (text curve offset, font units; v0.57b);
    sp = character spacing factor (Blender space_character, v0.64 letter tracking)"""
    face = face or _FACE['cur']; sp = round(sp, 4)
    key = (txt, emb) if (emb and face == 'arial' and sp == 1.0) else (txt if (face == 'arial' and sp == 1.0) else (txt, emb, face, sp))
    if key in _GL: return _GL[key]
    cu = bpy.data.curves.new('_LEG_TXT', 'FONT'); f = _font(face)
    if f: cu.font = f
    cu.body = txt; cu.size = 1.0; cu.resolution_u = 4; cu.fill_mode = 'BOTH'; cu.extrude = 0.0; cu.offset = emb
    cu.space_character = sp
    # v3: evaluate in a small private scene - updating the main view layer re-evaluated the whole aircraft for every new string
    # (300 CB labels took ~10 min)
    sc = bpy.data.scenes.get('_LEG_SCENE') or bpy.data.scenes.new('_LEG_SCENE')
    ob = bpy.data.objects.new('_LEG_TXT', cu); sc.collection.objects.link(ob)
    vl_ = sc.view_layers[0]; vl_.update()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(vl_.depsgraph))
    V = [(v.co.x, v.co.y) for v in me.vertices]; F = [tuple(p.vertices) for p in me.polygons]
    bpy.data.objects.remove(ob); bpy.data.curves.remove(cu); bpy.data.meshes.remove(me)
    if not V: V, F = [(0, 0), (1e-3, 0), (0, 1e-3)], [(0, 1, 2)]
    xs = [v[0] for v in V]; ys = [v[1] for v in V]
    _GL[key] = (V, F, (min(xs), max(xs), min(ys), max(ys)))
    return _GL[key]
TRACK_LOG = []
def text_vfm(txt, cap, cx, cy, z, mat, wmax=None, wfit=None, emb=0.0, face=None, track=False, hx=1.0):
    """centred flat text, cap height 'cap' mm, condensed to wmax mm if wider, or stretched / condensed to exactly wfit mm;
    emb: bolder strokes (outline offset in font units, ~0.02 = slightly bold; the overall height / width stay);
    face: 'arial' | 'din' | 'dinb' | 'dinc' | 'dincb' (default: leg_face()); v0.64: hx = glyph width factor (engraved DIN ~0.91);
    track: reach wfit by letter spacing (spacing 0.95 - 2.2, glyphs keep the hx proportion), only the remainder by stretching"""
    V, F, (x0, x1, y0, y1) = _glyphs(txt, emb, face)
    k = cap/max(1e-6, y1-y0); sx = k*hx
    if wfit and track and len(txt) > 1:
        W1 = x1-x0; Wt = wfit/(k*hx); W2 = (lambda b: b[1]-b[0])(_glyphs(txt, emb, face, 2.0)[2])
        f = 1.0+(Wt-W1)/(W2-W1) if W2-W1 > 1e-6 else 1.0; f = max(0.95, min(2.2, f))      # word spaces stay open
        V, F, (x0, x1, _y0, _y1) = _glyphs(txt, emb, face, f)
        TRACK_LOG.append((txt, round(f, 3), round(wfit/max(1e-6, (x1-x0)*k*hx), 3)))
    if wmax and (x1-x0)*sx > wmax: sx = wmax/(x1-x0)
    if wfit: sx = wfit/max(1e-6, x1-x0)
    xm, ym = (x0+x1)/2, (y0+y1)/2
    return [(((x-xm)*sx+cx)*mm, ((y-ym)*k+cy)*mm, z*mm) for x, y in V], list(F), [mat]*len(F)
def text_w(txt, cap, face=None, hx=1.0):
    V, F, (x0, x1, y0, y1) = _glyphs(txt, 0.0, face); return (x1-x0)*cap*hx/max(1e-6, y1-y0)
def rect_vfm(x0, x1, y0, y1, z, mat):
    return [(x0*mm, y0*mm, z*mm), (x1*mm, y0*mm, z*mm), (x1*mm, y1*mm, z*mm), (x0*mm, y1*mm, z*mm)], [(0, 1, 2, 3)], [mat]
def frame_vfm(cx, cy, w, h, t, z, mat):
    hx, hy = w/2, h/2
    o = [(cx-hx, cy-hy), (cx+hx, cy-hy), (cx+hx, cy+hy), (cx-hx, cy+hy)]
    i = [(cx-hx+t, cy-hy+t), (cx+hx-t, cy-hy+t), (cx+hx-t, cy+hy-t), (cx-hx+t, cy+hy-t)]
    V = [(x*mm, y*mm, z*mm) for x, y in o+i]
    F = [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    return V, F, [mat]*4
def join_vfm(parts):
    V, F, M = [], [], []
    for v, f, m in parts:
        o = len(V); V += v; F += [tuple(i+o for i in fc) for fc in f]; M += m
    return V, F, M
def legend_vfm(el, z, mat, mirror=False):
    """geometry of one legend element (dict from oh_sys.legend_spec) at height z (mm above the cap pivot)"""
    r, t = el['role'], el['text']; s = -1.0 if mirror else 1.0
    if r == 'upper': return text_vfm(t, 2.5, 0.0, 3.35, z, mat, 12.6)
    if r == 'lower': return text_vfm(t, 2.4, 0.0, -3.35, z, mat, 12.6)
    if r == 'lower_box': return join_vfm([frame_vfm(0.0, -3.35, 10.4, 4.5, 0.42, z, mat), text_vfm(t, 2.3, 0.0, -3.35, z, mat, 8.6)])
    if r == 'full':
        if ' ' in t and text_w(t, 2.6) > 12.6:
            a, b = t.split(' ', 1)
            return join_vfm([text_vfm(a, 2.4, 0.0, 1.8, z, mat, 12.6), text_vfm(b, 2.4, 0.0, -1.8, z, mat, 12.6)])
        return text_vfm(t, 2.6, 0.0, 0.0, z, mat, 12.6)
    if r == 'lower_l': return text_vfm(t, 2.3, -3.3, -3.35, z, mat, 5.6)      # FIRE squib buttons: 'DIS' (white) ...
    if r == 'lower_r': return text_vfm(t, 2.3, 3.2, -3.35, z, mat, 6.0)       # ... 'AGN' (green) on one line (handout / FCOM)
    if r == 'vloop':                                                           # LOOP FAIL: narrow lamp, L-O-O-P | F-A-I-L columns (FCOM)
        a_, b_ = (t.split(' ', 1)+[''])[:2]
        return join_vfm([text_vfm(ch, 2.2, xc, 4.95-3.3*k, z, mat) for xc, w in ((-1.45, a_), (1.45, b_)) for k, ch in enumerate(w)])
    if r == 'fb_h': return rect_vfm(-5.2, 5.2, 2.2, 3.8, z, mat)
    if r == 'fb_v': return rect_vfm(-0.8, 0.8, -4.6, 1.6, z, mat)
    if r == 'fb_vs': return rect_vfm(-0.8, 0.8, -4.6, -0.6, z, mat)          # fuel X-FEED: short stem clear of the bar (handout)
    if r == 'bar_h': return rect_vfm(-4.6, 4.6, 2.6, 4.0, z, mat)            # DE-ICE BLEED: horizontal bar in the upper half
    if r == 'sov_v':                                                           # engine SOV: vertical bar (open) ...
        xb = -2.4*s; return rect_vfm(xb-0.8, xb+0.8, -5.0, 5.0, z, mat)
    if r == 'sov_h':                                                           # ... and a short horizontal dash (closed)
        xh = 2.6*s; return rect_vfm(xh-1.8, xh+1.8, -0.8, 0.8, z, mat)
    if r == 'bar':
        xb = -3.6*s; return rect_vfm(xb-0.8, xb+0.8, -5.2, 5.2, z, mat)
    if r == 'off_v':
        xo = 2.6*s
        return join_vfm([frame_vfm(xo, 0.0, 4.4, 12.0, 0.42, z, mat)] +
                        [text_vfm(ch, 2.4, xo, y, z, mat) for ch, y in (('O', 3.4), ('F', 0.0), ('F', -3.4))])
    return rect_vfm(-0.5, 0.5, -0.5, 0.5, z, mat)

# ------------------------------------------------------------------ panel artwork (oh_art.py): lines, bus bars, arrows, dashes, labels
def _poly_vfm(pts, z, mat):
    """convex polygon (mm, CCW) -> fan"""
    V = [(x*mm, y*mm, z*mm) for x, y in pts]; return V, [tuple(range(len(pts)))], [mat]
def _pill(x0, x1, y0, y1, rl, rr, n=8):
    r = (y1-y0)/2; yc = (y0+y1)/2; pts = []
    if rr:
        for k in range(n+1): t = -math.pi/2+math.pi*k/n; pts.append((x1-r+r*math.cos(t), yc+r*math.sin(t)))
    else: pts += [(x1, y0), (x1, y1)]
    if rl:
        for k in range(n+1): t = math.pi/2+math.pi*k/n; pts.append((x0+r+r*math.cos(t), yc+r*math.sin(t)))
    else: pts += [(x0, y1), (x0, y0)]
    return pts
def art_vfm(A, cx, cy, s_mm, z, mat, mod, mat_g=None, mat_r='M_OH_PaintRed'):
    """all artwork of one panel (oh_art.ART[pid]) in the FRAME(cx, cy) of the panel (handout px -> local mm); white paint 'mat',
    green fuel lines 'mat_g' (keys: lines, thick, small_lines, glines, rlines, hair, strips, bars, arrows, dashes, ticks, vtext, title_dashes, brackets,
    labels, mlabels)"""
    L = lambda px, py: ((px-cx)*s_mm, -(py-cy)*s_mm)
    parts = []; LW = mod['LW']
    def seg(x0, y0, x1, y1, w, m=None):
        m = m or mat; (a, b), (c, d) = L(x0, y0), L(x1, y1)
        if abs(b-d) < 1e-6:   # horizontal
            lo, hi = min(a, c)-w/2, max(a, c)+w/2; parts.append(rect_vfm(lo, hi, b-w/2, b+w/2, z, m))
        else:
            lo, hi = min(b, d)-w/2, max(b, d)+w/2; parts.append(rect_vfm(a-w/2, a+w/2, lo, hi, z, m))
    for (x0, y0, x1, y1) in A.get('lines', []): seg(x0, y0, x1, y1, LW)
    for t_ in A.get('thick', []): seg(*t_[:4], (t_[4] if len(t_) > 4 else 2.0))                 # v0.64: optional width
    for (x0, y0, x1, y1) in A.get('small_lines', []): seg(x0, y0, x1, y1, 1.0)
    for (x0, y0, x1, y1) in A.get('glines', []): seg(x0, y0, x1, y1, LW, mat_g)
    for (x0, y0, x1, y1) in A.get('rlines', []): seg(x0, y0, x1, y1, LW, mat_r)              # v3: red ENGINE-section border
    for (x0, y0, x1, y1) in A.get('hair', []): seg(x0, y0, x1, y1, 0.45)                     # v3: CB panel strip edges / separators
    for (x0, y0, x1, y1) in A.get('strips', []):                                              # v3: light-blue CB label strips
        (a, b), (c, d) = L(x0, y0), L(x1, y1); parts.append(rect_vfm(min(a, c), max(a, c), min(b, d), max(b, d), z-0.12, 'M_OH_CBStrip'))
    for (kx, ky, r0, r1, angs) in A.get('ticks', []):                       # radial detent ticks, angle 0 = up the panel, + = clockwise
        x, y = L(kx, ky)
        for ag in angs:
            t = math.radians(ag); ux, uy = math.sin(t), math.cos(t); px_, py_ = -uy*0.4, ux*0.4
            a0, a1 = r0*s_mm, r1*s_mm
            q = [(x+ux*a0+px_, y+uy*a0+py_), (x+ux*a0-px_, y+uy*a0-py_), (x+ux*a1-px_, y+uy*a1-py_), (x+ux*a1+px_, y+uy*a1+py_)]
            if (q[1][0]-q[0][0])*(q[2][1]-q[0][1])-(q[1][1]-q[0][1])*(q[2][0]-q[0][0]) < 0: q = q[::-1]
            parts.append(_poly_vfm(q, z, mat))
    for vt in A.get('vtext', []):                                            # vertical letter stacks (S-O-V, A-U-T-O, T-E-S-T)
        txt, vx, vy0, pitch = vt[:4]; vc = vt[4] if len(vt) > 4 else mod.get('CAP_VTEXT', mod['CAP_LABEL'])   # v0.64: own cap
        for k, ch in enumerate(txt):
            x, y = L(vx, vy0+k*pitch); parts.append(text_vfm(ch, vc, x, y, z, mat, hx=A.get('hx', mod.get('LBL_HX', 1.0))))
    BT, BG = mod['BAR_T'], mod['BAR_GAP']
    for (x0, x1, y, rl, rr) in A.get('bars', []):
        (a, yc), (c, _) = L(x0, y), L(x1, y); H = 2*BT+BG
        pill = _pill(a, c, yc-H/2, yc+H/2, rl, rr)
        for (ya, yb) in ((yc+BG/2, yc+H/2+1), (yc-H/2-1, yc-BG/2)):
            cp = clip_poly(pill, a-1, c+1, ya, yb)
            if len(cp) >= 3: parts.append(_poly_vfm(cp, z, mat))
    AL, AW = mod['ARROW_L'], mod['ARROW_W']
    for (tx, ty, d) in A.get('arrows', []):
        x, y = L(tx, ty)
        dx, dy = {'R': (1, 0), 'L': (-1, 0), 'U': (0, 1), 'D': (0, -1)}[d]      # local: +y = up the panel = handout 'U'
        bx, by = x-dx*AL, y-dy*AL; px_, py_ = -dy*AW/2, dx*AW/2
        tri = [(x, y), (bx+px_, by+py_), (bx-px_, by-py_)]
        if (tri[1][0]-tri[0][0])*(tri[2][1]-tri[0][1])-(tri[1][1]-tri[0][1])*(tri[2][0]-tri[0][0]) < 0: tri = [tri[0], tri[2], tri[1]]
        parts.append(_poly_vfm(tri, z, mat))
    DON, DOFF = mod['DASH_ON'], mod['DASH_OFF']
    for (x0, y0, x1, y1) in A.get('dashes', []):
        (a, b), (c, d) = L(x0, y0), L(x1, y1); ln = math.hypot(c-a, d-b); ux, uy = (c-a)/ln, (d-b)/ln; t = 0.0
        while t < ln-0.5:
            t1 = min(ln, t+DON); p0 = (a+ux*t, b+uy*t); p1 = (a+ux*t1, b+uy*t1)
            if abs(uy) < 1e-6: parts.append(rect_vfm(min(p0[0], p1[0]), max(p0[0], p1[0]), b-LW/2, b+LW/2, z, mat))
            else: parts.append(rect_vfm(a-LW/2, a+LW/2, min(p0[1], p1[1]), max(p0[1], p1[1]), z, mat))
            t += DON+DOFF
    for (x0, x1, y) in A.get('title_dashes', []): seg(x0, y, x1, y, LW)
    for (x0, x1, yt, yb, r) in A.get('brackets', []):                        # open-top U bracket round a stacked switch pair
        w = mod['BRK_W']; (a, t), (c, bb) = L(x0, yt), L(x1, yb); rm = r*s_mm   # (centre-line px, corner radius px; stroke mm)
        path = [(a, t), (a, bb+rm)]
        path += [(a+rm-rm*math.cos(math.pi/2*k/6), bb+rm-rm*math.sin(math.pi/2*k/6)) for k in range(1, 7)]
        path += [(c-rm, bb)]
        path += [(c-rm+rm*math.sin(math.pi/2*k/6), bb+rm-rm*math.cos(math.pi/2*k/6)) for k in range(1, 7)]
        path += [(c, t)]
        for (p0, p1) in zip(path, path[1:]):
            dx, dy = p1[0]-p0[0], p1[1]-p0[1]; ln = math.hypot(dx, dy)
            if ln < 1e-6: continue
            nx, ny = -dy/ln*w/2, dx/ln*w/2; ex_, ey_ = dx/ln*w*0.15, dy/ln*w*0.15     # small overlap at the joints
            q = [(p0[0]-ex_+nx, p0[1]-ey_+ny), (p0[0]-ex_-nx, p0[1]-ey_-ny), (p1[0]+ex_-nx, p1[1]+ey_-ny), (p1[0]+ex_+nx, p1[1]+ey_+ny)]
            if (q[1][0]-q[0][0])*(q[2][1]-q[0][1])-(q[1][1]-q[0][1])*(q[2][0]-q[0][0]) < 0: q = q[::-1]
            parts.append(_poly_vfm(q, z, mat))
    # v0.64 (the author's close-ups): cap heights through mod['CAP_MAP'] (labels 2.7 -> 3.9 mm, titles 4.1 -> 4.4 mm); labels reach the
    # handout width by letter spacing (track); titles keep the font's own width (handout width only as a maximum) unless the
    # entry carries 'fit' (photo-measured width); titles in A['title_face'] ('dinb' = bold where the photo shows bold titles)
    CM = mod.get('CAP_MAP', {}); TT = mod.get('CAP_TITLE', 4.1); HX = A.get('hx', mod.get('LBL_HX', 1.0)); TR = A.get('track', True)
    for lab in A.get('labels', []):
        txt, px, py, cap, wpx = lab[:5]; opt = lab[5] if len(lab) > 5 else ''
        x, y = L(px, py); title = cap >= TT-1e-6; c2 = cap if 'abs' in opt else CM.get(cap, cap)
        if title and 'fit' not in opt:
            parts.append(text_vfm(txt, c2, x, y, z, mat, wmax=(wpx*s_mm if wpx else None), face=A.get('title_face'), hx=HX))
        else:
            parts.append(text_vfm(txt, c2, x, y, z, mat, wfit=(wpx*s_mm if wpx else None), face=(A.get('title_face') if title else None), track=TR, hx=HX))
    for lab in A.get('mlabels', []):                                                        # v3: condensed only if wider than wpx
        txt, px, py, cap, wpx = lab[:5]
        x, y = L(px, py); parts.append(text_vfm(txt, CM.get(cap, cap), x, y, z, mat, wmax=wpx*s_mm, hx=HX))
    # v0.64: painted frames round switch-light groups (OXY / ECS X-BLEED + bleed row), broken where a mimic line crosses
    for (pts_px, rads_px) in A.get('frames', []):
        P_ = [L(px_, py_) for px_, py_ in pts_px]
        parts.append(broken_path_vfm(round_path(P_, [r*s_mm for r in rads_px]), mod.get('OL_W', 0.5), z, mat,
                                     art_segs(A, cx, cy, s_mm, mod), mod.get('OL_CLR', 1.3)))
    return join_vfm(parts)

# ------------------------------------------------------------------ v0.64: painted outlines broken where mimic lines cross
def art_segs(A, cx, cy, s_mm, mod):
    """mimic-line segments of a panel's art as (ax, ay, bx, by, half_width) in mm, origin at handout px (cx, cy), +y up the panel"""
    L = lambda px, py: ((px-cx)*s_mm, -(py-cy)*s_mm); LW = mod['LW']; out = []
    for key, w in (('lines', LW), ('thick', 2.0), ('small_lines', 1.0), ('glines', LW), ('rlines', LW)):
        for t_ in A.get(key, []):
            (a, b), (c, d) = L(t_[0], t_[1]), L(t_[2], t_[3]); out.append((a, b, c, d, (t_[4] if len(t_) > 4 else w)/2))
    H = 2*mod['BAR_T']+mod['BAR_GAP']
    for (x0, x1, y, rl, rr) in A.get('bars', []):
        (a, b), (c, d) = L(x0, y), L(x1, y); out.append((a, b, c, d, H/2))
    return out
def round_path(P, rads, n=6):
    """closed polygon (mm) -> polyline with corner arcs (radius per corner, convex or concave)"""
    out = []; m = len(P)
    for i in range(m):
        p0, p1, p2 = P[i-1], P[i], P[(i+1) % m]; r = rads[i] if isinstance(rads, (list, tuple)) else rads
        d1 = (p0[0]-p1[0], p0[1]-p1[1]); d2 = (p2[0]-p1[0], p2[1]-p1[1])
        l1, l2 = math.hypot(*d1), math.hypot(*d2); d1 = (d1[0]/l1, d1[1]/l1); d2 = (d2[0]/l2, d2[1]/l2)
        ang = math.acos(max(-1.0, min(1.0, d1[0]*d2[0]+d1[1]*d2[1])))
        if r <= 1e-6 or ang > math.pi-1e-3: out.append(p1); continue
        t = min(r/math.tan(ang/2), 0.45*l1, 0.45*l2); r = t*math.tan(ang/2)
        a_ = (p1[0]+d1[0]*t, p1[1]+d1[1]*t); b_ = (p1[0]+d2[0]*t, p1[1]+d2[1]*t)
        bx, by = d1[0]+d2[0], d1[1]+d2[1]; bl = math.hypot(bx, by); h = r/math.sin(ang/2)
        c = (p1[0]+bx/bl*h, p1[1]+by/bl*h)
        a0 = math.atan2(a_[1]-c[1], a_[0]-c[0]); a1 = math.atan2(b_[1]-c[1], b_[0]-c[0]); da = (a1-a0+math.pi) % (2*math.pi)-math.pi
        for k in range(n+1): out.append((c[0]+r*math.cos(a0+da*k/n), c[1]+r*math.sin(a0+da*k/n)))
    return out
def rrect_path(cx, cy, hx, hy, r, n=6):
    return round_path([(cx-hx, cy-hy), (cx+hx, cy-hy), (cx+hx, cy+hy), (cx-hx, cy+hy)], r, n)
def _dseg(p, s):
    ax, ay, bx, by = s[:4]; vx, vy = bx-ax, by-ay; L2 = vx*vx+vy*vy
    t = 0.0 if L2 < 1e-12 else max(0.0, min(1.0, ((p[0]-ax)*vx+(p[1]-ay)*vy)/L2))
    return math.hypot(p[0]-ax-vx*t, p[1]-ay-vy*t)
def broken_path_vfm(path, w, z, mat, segs, clr, step=0.2):
    """closed centre-line path (mm) painted w wide, left out within (half line width + clr) of any segment in segs"""
    D = []; m = len(path)
    for i in range(m):
        p0, p1 = path[i], path[(i+1) % m]; ln = math.hypot(p1[0]-p0[0], p1[1]-p0[1]); k = max(1, int(ln/step+0.5))
        for j in range(k): D.append((p0[0]+(p1[0]-p0[0])*j/k, p0[1]+(p1[1]-p0[1])*j/k))
    n = len(D); keep = [all(_dseg(q, s) > s[4]+clr for s in segs) for q in D]
    closed = all(keep)
    if closed: runs = [list(range(n))+[0]]
    elif not any(keep): return [], [], []
    else:
        st = next(i for i in range(n) if not keep[i]); runs = []; cur = []
        for j in range(1, n+1):
            i = (st+j) % n
            if keep[i]: cur.append(i)
            elif cur: runs.append(cur); cur = []
        if cur: runs.append(cur)
    V, F = [], []
    for run in runs:
        if len(run) < 2: continue
        o = len(V)
        for a, i in enumerate(run):
            if closed: ip, inx = (run[a-1] if a > 0 else run[-2]), (run[a+1] if a < len(run)-1 else run[1])
            else: ip, inx = run[max(0, a-1)], run[min(len(run)-1, a+1)]
            tx, ty = D[inx][0]-D[ip][0], D[inx][1]-D[ip][1]; tl = math.hypot(tx, ty) or 1.0
            nx, ny = -ty/tl*w/2, tx/tl*w/2
            V += [((D[i][0]+nx)*mm, (D[i][1]+ny)*mm, z*mm), ((D[i][0]-nx)*mm, (D[i][1]-ny)*mm, z*mm)]
        for a in range(len(run)-1):
            q = (o+2*a, o+2*a+1, o+2*a+3, o+2*a+2)
            ax_, ay_ = V[q[1]][0]-V[q[0]][0], V[q[1]][1]-V[q[0]][1]; bx_, by_ = V[q[2]][0]-V[q[0]][0], V[q[2]][1]-V[q[0]][1]
            F.append(q if ax_*by_-ay_*bx_ > 0 else q[::-1])
    return V, F, [mat]*len(F)
