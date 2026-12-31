# r3 open-pose rails (DOOR_MainRails_L) geometry, WORLD coords at frame 100 (door open).  -> r3_parts.json (+ preview projection)
# Parts fitted to the author's open-airstair photo (camera H_joint_k1) and attached to our own door / stair / frame geometry:
#   aft rail (up-turned top end, bracket to the aft jamb, straight to the free end, dark end plug) + strut to the aft side-plate top edge,
#   forward rail (narrow inverted U: chrome leg standing on the forward arm, black grip leg down to a bracket on the forward jamb),
#   white hinge arms both sides (jamb pivot boss -> side-plate outer face), D-shaped hinge ears with an oval hole both sides.
import numpy as np, json
YC = 5.48; mirY = lambda p: np.array([p[0], 2 * YC - p[1], p[2]])
zedge = lambda x: 1.75 - (x - 1.08) * (1.75 - 1.092) / (2.22 - 1.08)
UV = {'chrome': (0.5115, 0.1606), 'alu': (0.5115, 0.1606), 'dark': (0.23236, 0.08844), 'white': (0.5213, 0.12286)}
MAT = {'chrome': 'M_Chrome', 'alu': 'M_Alu', 'dark': 'M_Dark', 'white': 'M_StairWhite'}
PARTS = []
def add(name, V, F, kind, smooth):
    PARTS.append({'name': name, 'v': np.round(np.array(V, float), 5).tolist(), 'f': [list(map(int, f)) for f in F], 'mat': MAT[kind], 'uv': UV[kind], 'smooth': smooth})
def fillet(pts, rb, n=8):
    pts = [np.array(p, float) for p in pts]; out = [pts[0]]
    for i in range(1, len(pts) - 1):
        a, b, c = pts[i - 1], pts[i], pts[i + 1]; u = (a - b) / np.linalg.norm(a - b); w = (c - b) / np.linalg.norm(c - b)
        ang = np.arccos(np.clip(u @ w, -1, 1)); d = rb / np.tan(ang / 2)
        d = min(d, 0.45 * np.linalg.norm(a - b), 0.45 * np.linalg.norm(c - b)); r = d * np.tan(ang / 2)
        p0 = b + u * d; p1 = b + w * d; bis = (u + w) / np.linalg.norm(u + w); cen = b + bis * (r / np.sin(ang / 2))
        v0 = p0 - cen; v1 = p1 - cen; th = np.arccos(np.clip(v0 @ v1 / (np.linalg.norm(v0) * np.linalg.norm(v1)), -1, 1))
        for k in range(n + 1):
            t = k / n; q = (np.sin((1 - t) * th) * v0 + np.sin(t * th) * v1) / np.sin(th); out.append(cen + q)
    out.append(pts[-1]); return out
def densify(pts, step=0.08):
    out = [pts[0]]
    for a, b in zip(pts[:-1], pts[1:]):
        n = max(1, int(np.ceil(np.linalg.norm(b - a) / step)))
        for k in range(1, n + 1): out.append(a + (b - a) * k / n)
    return out
def tube(name, path, r, kind, sides=12, cap0='flat', cap1='flat', rb=0.05):
    P = densify(fillet(path, rb)) if len(path) > 2 else densify([np.array(p, float) for p in path])
    P = [p for i, p in enumerate(P) if i == 0 or np.linalg.norm(p - P[i - 1]) > 1e-6]
    T = [P[1] - P[0]] + [P[i + 1] - P[i - 1] for i in range(1, len(P) - 1)] + [P[-1] - P[-2]]; T = [t / np.linalg.norm(t) for t in T]
    ref = np.array([0, 1.0, 0]) if abs(T[0][1]) < 0.9 else np.array([1.0, 0, 0]); N = np.cross(T[0], ref); N /= np.linalg.norm(N); V = []; F = []
    for i, (p, t) in enumerate(zip(P, T)):
        if i: N = N - (N @ t) * t; N /= np.linalg.norm(N)                         # rotation-minimising (projection) frame
        B = np.cross(t, N)
        for k in range(sides):
            a = 2 * np.pi * k / sides; V.append(p + r * (np.cos(a) * N + np.sin(a) * B))
    m = len(P)
    for i in range(m - 1):
        for k in range(sides): F.append([i * sides + k, i * sides + (k + 1) % sides, (i + 1) * sides + (k + 1) % sides, (i + 1) * sides + k])
    for end, cap in ((0, cap0), (m - 1, cap1)):
        ring = [end * sides + k for k in range(sides)]
        if cap == 'dome':                                                       # r3d: hemisphere (3 rings + pole), was a cone
            t = T[end] * (1 if end else -1); prev = ring
            Nn = V[ring[0]] - P[end]; Nn /= np.linalg.norm(Nn); Bn = np.cross(T[end], Nn)
            for phi in np.radians([30, 55, 75]):
                cur = []
                for k in range(sides):
                    a = 2 * np.pi * k / sides; V.append(P[end] + t * r * np.sin(phi) + r * np.cos(phi) * (np.cos(a) * Nn + np.sin(a) * Bn)); cur.append(len(V) - 1)
                for k in range(sides): F.append([prev[k], prev[(k + 1) % sides], cur[(k + 1) % sides], cur[k]])
                prev = cur
            V.append(P[end] + t * r); ci = len(V) - 1
            for k in range(sides): F.append([prev[k], prev[(k + 1) % sides], ci])
        else: F.append(ring[::-1] if end == 0 else ring)
    add(name, V, F, kind, True)
def cyl(name, a, b, r, kind, sides=16): tube(name, [a, b], r, kind, sides)
def box(name, c, ax, half, kind):                                               # oriented box: centre, 3 unit axes, half sizes
    c = np.array(c, float); V = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1): V.append(c + sx * half[0] * ax[0] + sy * half[1] * ax[1] + sz * half[2] * ax[2])
    F = [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]]; add(name, V, F, kind, False)
def slab(name, outline, holes, y0, y1, kind):                                   # 2D (BL, WL) outline extruded along Y; holes -> bridged quads
    import itertools
    o = [np.array(p, float) for p in outline]; V = []; F = []
    if not holes:
        n = len(o); V = [np.array([p[0], y0, p[1]]) for p in o] + [np.array([p[0], y1, p[1]]) for p in o]
        F.append(list(range(n))[::-1]); F.append([n + i for i in range(n)])
        for i in range(n): j = (i + 1) % n; F.append([i, j, n + j, n + i])
        add(name, V, F, kind, False); return
    # one hole: ring between the outline (resampled) and the hole (same count), quads between them
    h = [np.array(p, float) for p in holes[0]]; n = len(h)
    oc = np.mean(o, 0); hc = np.mean(h, 0)
    def at_ang(poly, cen, a):
        best = None
        for p, q in zip(poly, poly[1:] + poly[:1]):
            d = np.array([np.cos(a), np.sin(a)]); M = np.array([d, p - q]).T
            try: t, s = np.linalg.solve(M, p - cen)
            except np.linalg.LinAlgError: continue
            if t > 0 and -1e-9 <= s <= 1 + 1e-9:
                if best is None or t < best: best = t
        return cen + best * np.array([np.cos(a), np.sin(a)])
    angs = [np.arctan2(*(p - hc)[::-1]) for p in h]
    oo = [at_ang(o, hc, a) for a in angs]
    for ring2, y in ((oo, y0), (h, y0), (oo, y1), (h, y1)): V += [np.array([p[0], y, p[1]]) for p in ring2]
    O0, H0, O1, H1 = 0, n, 2 * n, 3 * n
    for i in range(n):
        j = (i + 1) % n
        F.append([O0 + j, O0 + i, H0 + i, H0 + j]); F.append([O1 + i, O1 + j, H1 + j, H1 + i])
        F.append([O0 + i, O0 + j, O1 + j, O1 + i]); F.append([H0 + j, H0 + i, H1 + i, H1 + j])
    add(name, V, F, kind, False)
def bar(name, Pa, Fa, w, th, kind, n=8):                                        # flat bar with round ends, face normal ~ +-Y
    Pa, Fa = np.array(Pa, float), np.array(Fa, float); d = (Fa - Pa) / np.linalg.norm(Fa - Pa)
    wd = np.cross(d, [0, 1.0, 0]); wd /= np.linalg.norm(wd); td = np.cross(wd, d); td /= np.linalg.norm(td)
    out = []
    for k in range(n + 1): a = np.pi / 2 + np.pi * k / n; out.append(Fa + (w / 2) * (np.cos(a) * wd + np.sin(a) * -d) * 1 + 0 * d)
    out = [Fa + (w / 2) * (np.cos(np.pi * k / n) * wd + np.sin(np.pi * k / n) * d) for k in range(n + 1)]
    out += [Pa + (w / 2) * (np.cos(np.pi + np.pi * k / n) * wd + np.sin(np.pi + np.pi * k / n) * d) for k in range(n + 1)]
    m = len(out); V = [p - td * th / 2 for p in out] + [p + td * th / 2 for p in out]
    F = [list(range(m))[::-1], [m + i for i in range(m)]] + [[i, (i + 1) % m, m + (i + 1) % m, m + i] for i in range(m)]
    add(name, V, F, kind, False)
# ================= layout (world, frame 100)
R_RAIL, R_STRUT = 0.016, 0.012
T0 = np.array([1.003, 5.78, 2.518]); E = np.array([2.175, 5.78, 1.744])
T = T0 + 0.07 * (E - T0); U = np.array([T[0] - 0.005, 5.78, T[2] + 0.15])      # r3b: top on our jamb edge (liner return x 1.08), same rail line
tube('aft_rail', [U, T, E], R_RAIL, 'chrome', cap0='dome', cap1='flat', rb=0.06)
de = (E - T) / np.linalg.norm(E - T); cyl('aft_rail_plug', E - de * 0.004, E + de * 0.012, R_RAIL * 0.92, 'dark')
cyl('aft_bracket', T + np.array([0, 0.0, -0.02]), np.array([T[0], 5.826, T[2] - 0.02]), 0.011, 'alu')
cyl('aft_bracket_base', np.array([T[0], 5.821, T[2] - 0.02]), np.array([T[0], 5.829, T[2] - 0.02]), 0.024, 'alu')
S0 = np.array([1.76, 5.712, zedge(1.76)]); S1 = T0 + 0.905 * (E - T0)
slope = np.array([1.0, 0, -0.577]); slope /= np.linalg.norm(slope); nrm = np.cross([0, 1.0, 0], slope); nrm = nrm if nrm[2] > 0 else -nrm
box('strut_clamp', S0 + nrm * 0.012, [slope, np.array([0, 1.0, 0]), nrm], [0.03, 0.022, 0.016], 'alu')
tube('aft_strut', [S0 + nrm * 0.026 + np.array([0, 0.008, 0]), S1], R_STRUT, 'chrome')
cyl('strut_clip', S1 - de * 0.025, S1 + de * 0.025, R_RAIL + 0.004, 'alu')
# hinge arms (mirror pair)
PA = np.array([1.07, 5.81, 2.20]);                                              # r3b: pivot on our jamb edge (liner return)
FA = np.array([1.40, 5.727, zedge(1.40) - 0.049])
for side, f in (('aft', lambda p: p), ('fwd', mirY)):
    P_, F_ = f(PA), f(FA); s = 1 if side == 'aft' else -1
    bar('arm_' + side, P_, F_, 0.045, 0.014, 'white')
    cyl('arm_pivot_' + side, f(np.array([PA[0], 5.829, PA[2]])), f(np.array([PA[0], 5.817, PA[2]])), 0.024, 'alu')
    cyl('arm_pin_' + side, f(np.array([PA[0], 5.804, PA[2]])), f(np.array([PA[0], 5.796, PA[2]])), 0.011, 'alu')
    cyl('arm_foot_' + side, f(np.array([FA[0], 5.712, FA[2]])), f(np.array([FA[0], 5.738, FA[2]])), 0.02, 'alu')
# forward rail: narrow inverted U, chrome leg on the forward arm, black grip leg to the forward jamb
PF, FF = mirY(PA), mirY(FA); tC = (FF[1] - 5.197) / (FF[1] - PF[1]); C0 = FF + tC * (PF - FF) + np.array([0, 0, 0.012]);   # r3b: on the fwd arm at STA 5.197
C1 = np.array([C0[0], C0[1], 2.316]); G1 = np.array([1.08, 5.155, 2.316]); G = np.array([1.08, 5.155, 2.12])
tube('fwd_rail', [C0, C1, G1, G], R_RAIL, 'chrome', cap0='flat', cap1='flat', rb=0.04)
tube('fwd_grip', [np.array([1.08, 5.155, 2.262]), np.array([1.08, 5.155, 2.128])], R_RAIL + 0.0045, 'dark', sides=12)
cyl('fwd_socket', C0 - np.array([0, 0, 0.03]), C0 + np.array([0, 0, 0.03]), 0.021, 'alu')
cyl('fwd_bracket', np.array([1.08, 5.155, 2.135]), np.array([1.08, 5.134, 2.135]), 0.011, 'alu')
cyl('fwd_bracket_base', np.array([1.08, 5.139, 2.135]), np.array([1.08, 5.131, 2.135]), 0.024, 'alu')
# D-shaped hinge ears with an oval hole, outside the side plates, both sides
cE = np.array([1.17, 1.575]); ao, bo = 0.205, 0.225
out = [cE + [ao * np.cos(a), bo * np.sin(a)] for a in np.radians(np.linspace(0, 117, 14))]      # r3b: stops at BL ~1.077 (door top edge inboard)
out += [np.array([out[-1][0], 1.575])]
hole = [np.array([1.17, 1.668]) + [0.034 * np.cos(a), 0.05 * np.sin(a)] for a in np.radians(np.arange(0, 360, 360 / 24))]
slab('ear_aft', out, [hole], 5.715, 5.727, 'white')
slab('ear_fwd', out, [hole], 2 * YC - 5.727, 2 * YC - 5.715, 'white')
json.dump({'parts': PARTS, 'note': 'world coords @ frame 100; DOOR_MainRails_L r3 (photo match)'}, open('r3_parts.json', 'w'))
print('parts', len(PARTS), 'verts', sum(len(p['v']) for p in PARTS), 'faces', sum(len(p['f']) for p in PARTS))
for p in PARTS: print('  %-18s %-13s v %4d f %4d' % (p['name'], p['mat'], len(p['v']), len(p['f'])))
