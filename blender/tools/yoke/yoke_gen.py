#!/usr/bin/env python3
"""DO328JET control wheel (yoke) v3 surface generator (2026-10-09, yoke pass).
the author: 'really nail the shape of the yoke ... as true to life as possible'.

Silhouette: TMJ 27 Fig. 21 'Elevator Main Trim Switches' (vector art, page 35 rendered at 600 dpi, captain yoke crop
origin (1000, 1380)): f21L_mask.png (wheel + column, column cut off here), pad_dark.png (pad outline, crop (480, 380)).
Scale 3.895 px/mm = width 323 mm (photos 'full cockpit and yoke shape.JPG' and 'cockpit main panel.jpg' agree, ~2 %).
Depth (fore-aft) shape from the photos ('ultra high qualiry cockpit.jpg' 5820 px - both yokes from above-behind, the author's night
photo, the blue-cockpit photos) - ESTIMATED:
  * ring / horns: round tubes (Poisson inflation, h = sqrt(2u) is an exact circle for a long strip)
  * hub: flat shield pad on the aft face (pad outline + 5 mm plateau at Y_PAD), rounded hump that runs forward into a round
    boss on the roll axis (r 36 mm) ending 72 mm forward of the wheel mid-plane, where the column elbow collar starts
  * outboard horn head: flattened paddle, flat aft face for the switch block / AP DISC / PTT (Y_HEAD aft, Y_HEADF fwd)
  * inboard horn knob: slightly flattened
Local frame (mm): x outboard (+ = captain's left = +BL), z up in the wheel plane, y aft along the roll axis; origin on the roll
axis at the wheel mid-plane (crop pixel (675, 640)).
Output: yoke_mesh.npz (verts int16 in 0.01 mm, faces int32, marching cubes 0.7 mm + Taubin smoothing - decimated in Blender),
        yoke_parts.json (switch anchor points / normals on the surface, pad outline, outline stats)
usage: python3 yoke_gen.py <out dir> [--preview]"""
import sys, os, json, math
import numpy as np
from PIL import Image
from scipy import ndimage, sparse
from scipy.sparse.linalg import spsolve
from skimage import measure

HERE = os.path.dirname(os.path.abspath(__file__))
PXMM = 3.895; CX, CZ = 675.0, 640.0           # crop px of the roll axis
G = 0.5                                        # 2D grid, mm
X0, X1, Z0, Z1 = -172.0, 172.0, -60.0, 160.0
Y_PAD = 25.0        # pad plateau (aft), mm
PAD_MARGIN = 12.0   # plateau beyond the pad outline (flat to 2 mm outside it, then a 10 mm roll-off)
PAD_EDGE = 10.0     # plateau rounding (in-plane)
Y_HEAD, Y_HEADF = 14.0, 17.0       # outboard head paddle half depths (aft / fwd)
KNOB = 17.0                        # inboard knob half depth limit
BOSS_R, BOSS_Y, BOSS_FIL = 36.0, -72.0, 8.0
HUB_OPEN = 26.0                    # hub outline = silhouette opened with a 26 mm disk (drops the ring tubes, keeps the hump)
HUB_Y0, HUB_Y1, HUB_R = -60.0, 4.0, 18.0   # hub body: rounded extrusion of that outline fore-aft, edge radius
HUB_TAPER = 0.80                   # outline scale at the forward end (about the roll axis), from y -20 on

def px2mm(px, py): return (CX - px) / PXMM, (CZ - py) / PXMM
def mm2px(x, z): return CX - x * PXMM, CZ - z * PXMM

def silhouette():
    m = np.array(Image.open(os.path.join(HERE, 'ref', 'f21L_mask.png')).convert('L')) > 127
    # leader line (Fig. 21 callout) cuts a slit through the outboard head: paint it, then make the outline round there (convex hull)
    from skimage.draw import line as dline
    from skimage.morphology import convex_hull_image
    for o in range(-6, 7):
        rr, cc = dline(158 + o, 260, 114 + o, 331); m[rr, cc] = True
    w = m[80:160, 285:375]; m[80:160, 285:375] = convex_hull_image(w) & (ndimage.binary_dilation(w, iterations=8))
    m = ndimage.binary_fill_holes(m)
    H, W = m.shape
    # column cut + wheel bottom under the hub: parabola through the visible bottom edge (x 425 -> y 800, 484 -> 810), vertex (675, 824)
    a = 0.000430; out = m.copy()
    for x in range(440, 911):
        yb = 824.0 - a * (x - 675.0) ** 2
        col = np.nonzero(m[:, x])[0]
        if len(col) == 0: continue
        out[:, x] = False; out[col[0]:int(round(yb)) + 1, x] = True
    out = ndimage.gaussian_filter(out.astype(float), 1.6) > 0.5
    return out

def pad_outline():
    d = np.array(Image.open(os.path.join(HERE, 'ref', 'pad_dark.png')).convert('L')) > 127
    ys, xs = np.nonzero(d); xs = xs + 480.0; ys = ys + 380.0
    cx, cy = xs.mean(), ys.mean()
    ang = np.arctan2(ys - cy, xs - cx); P = []
    for k in range(180):                                     # mean radius per angular bin -> closed polygon
        a0 = -math.pi + 2 * math.pi * k / 180; sel = np.abs(np.angle(np.exp(1j * (ang - a0)))) < math.pi / 180
        if sel.any():
            r = np.hypot(xs[sel] - cx, ys[sel] - cy).mean(); P.append((cx + r * math.cos(a0), cy + r * math.sin(a0)))
    P = np.array(P)
    for _ in range(2): P = (np.roll(P, 1, 0) + 2 * P + np.roll(P, -1, 0)) / 4      # light smoothing
    return np.array([px2mm(px, py) for px, py in P])

def grid():
    xs = np.arange(X0, X1 + 1e-6, G); zs = np.arange(Z0, Z1 + 1e-6, G)
    return xs, zs

def sample_mask(m, xs, zs):
    X, Z = np.meshgrid(xs, zs)                               # rows = z
    px, py = mm2px(X, Z)
    return ndimage.map_coordinates(m.astype(float), [py, px], order=1, cval=0.0) > 0.5

def poisson(mask):
    idx = -np.ones(mask.shape, int); ii = np.nonzero(mask); n = len(ii[0]); idx[ii] = np.arange(n)
    rows, cols, vals = [], [], []
    r, c = ii
    rows.append(np.arange(n)); cols.append(np.arange(n)); vals.append(np.full(n, 4.0))
    for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        rr, cc = r + dr, c + dc
        ok = (rr >= 0) & (rr < mask.shape[0]) & (cc >= 0) & (cc < mask.shape[1])
        j = np.full(n, -1); j[ok] = idx[rr[ok], cc[ok]]
        sel = j >= 0
        rows.append(np.arange(n)[sel]); cols.append(j[sel]); vals.append(np.full(sel.sum(), -1.0))
    A = sparse.csr_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))), shape=(n, n))
    u = np.zeros(mask.shape); u[ii] = spsolve(A, np.full(n, G * G))
    return u

def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1); return b * (1 - h) + a * h - k * h * (1 - h)
def smax(a, b, k): return -smin(-a, -b, k)
def sstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1); return t * t * (3 - 2 * t)

def poly_mask(P, xs, zs):
    from matplotlib.path import Path
    X, Z = np.meshgrid(xs, zs)
    return Path(P).contains_points(np.c_[X.ravel(), Z.ravel()]).reshape(X.shape)

def fields():
    m = silhouette(); xs, zs = grid(); X, Z = np.meshgrid(xs, zs)
    M = sample_mask(m, xs, zs)
    din = ndimage.distance_transform_edt(M) * G; dout = ndimage.distance_transform_edt(~M) * G
    u = poisson(M); ht = np.sqrt(np.maximum(0, 2 * u))
    pad = pad_outline(); PM = poly_mask(pad, xs, zs)
    dpad_in = ndimage.distance_transform_edt(PM) * G; dpad_out = ndimage.distance_transform_edt(~PM) * G
    sd_slab = np.where(PM, dpad_in, -dpad_out) + PAD_MARGIN               # >0 inside pad outline + margin
    sd_slab = ndimage.gaussian_filter(np.minimum(sd_slab, din), 1.0 / G)    # never beyond the silhouette; blur the 0.5 mm steps
    t = np.clip(sd_slab / PAD_EDGE, 0, 1)
    slab = np.where(sd_slab > 0, Y_PAD * np.sqrt(1 - (1 - t) ** 2), -1.0)
    # zones: hub (|x| < 75, z < 75), outboard head (x > 60, z > 85), inboard knob (x < -60, z > 75)
    w_head = sstep(70.0, 92.0, Z) * sstep(40.0, 60.0, X)
    w_knob = sstep(75.0, 95.0, Z) * sstep(-40.0, -60.0, X)
    w_hub = sstep(95.0, 70.0, np.abs(X)) * sstep(95.0, 75.0, Z)
    # aft
    aft = ht.copy()
    aft = aft * (1 - w_head) + smin(ht, np.full_like(ht, Y_HEAD), 6.0) * w_head
    aft = aft * (1 - w_knob) + smin(ht, np.full_like(ht, KNOB), 4.0) * w_knob
    hub_aft = smax(smin(ht, np.full_like(ht, Y_PAD - 1.0), 6.0), slab, 3.0)
    aft = aft * (1 - w_hub) + hub_aft * w_hub
    # fwd
    fwd = ht.copy()
    fwd = fwd * (1 - w_head) + smin(ht, np.full_like(ht, Y_HEADF), 4.0) * w_head
    fwd = fwd * (1 - w_knob) + smin(ht, np.full_like(ht, KNOB), 4.0) * w_knob
    # hub body runs further forward (photos from above: a big rounded casting round the roll-axis bearing); its lower forward face
    # rolls back into the bottom bar
    # (the hub body itself is a 3D primitive in surface(): HUB_* below)
    from skimage.morphology import disk
    H2 = ndimage.binary_opening(np.pad(M, 80), structure=disk(int(HUB_OPEN / G)))[80:-80, 80:-80]
    H2 = ndimage.gaussian_filter(H2.astype(float), 2.0) > 0.5
    lab, _ = ndimage.label(H2); H2 = lab == lab[int(round((0 - Z0) / G)), int(round((0 - X0) / G))]      # the hub only (not the head)
    D2 = ndimage.gaussian_filter(np.where(H2, -ndimage.distance_transform_edt(H2), ndimage.distance_transform_edt(~H2)) * G, 3.0 / G)
    gu = np.hypot(*np.gradient(2 * u, G)); _, (iz, ix) = ndimage.distance_transform_edt(~M, return_indices=True)
    edge = M & ~ndimage.binary_erosion(M); gb = np.where(edge, gu, 0)
    gb = ndimage.maximum_filter(gb, 5); gout = np.maximum(gb[iz, ix], 4.0)
    aft = np.where(M, aft, -gout * dout); fwd = np.where(M, fwd, -gout * dout)
    # smooth form for the 3D field: centre c = (aft - fwd) / 2, half depth r = (aft + fwd) / 2, F = r^2 - (y - c)^2 (inside <=> -fwd <= y
    # <= aft); r^2 ~ 2u is linear across the silhouette, so a 1 mm blur removes the 0.5 mm mask stair-steps without moving the edge
    ins = (aft > 0) & (fwd > 0)
    R2 = np.where(ins, ((aft + fwd) / 2) ** 2, np.minimum(aft, fwd)); C = np.where(ins, (aft - fwd) / 2, 0.0)
    R2 = ndimage.gaussian_filter(R2, 1.0 / G); C = ndimage.gaussian_filter(C, 1.0 / G)
    return dict(xs=xs, zs=zs, M=M, ht=ht, aft=aft, fwd=fwd, pad=pad, din=din, D2=D2, H2=H2, R2=R2, C=C)

def surface(F, step=1.0):
    xs, zs = F['xs'], F['zs']
    # resample the 2D fields to the 3D step
    xi = np.arange(X0, X1 + 1e-6, step); zi = np.arange(Z0, Z1 + 1e-6, step)
    gx = (xi - X0) / G; gz = (zi - Z0) / G
    GZ, GX = np.meshgrid(gz, gx, indexing='ij')
    R2 = ndimage.map_coordinates(F['R2'], [GZ, GX], order=3); C = ndimage.map_coordinates(F['C'], [GZ, GX], order=3)
    yi = np.arange(-80.0, 32.0 + 1e-6, step)
    # implicit F ~ h^2 - y^2: smooth at the silhouette, where h ~ sqrt(d) (2u is linear in d); outside: -g d_out with g = |grad h^2| at
    # the nearest boundary point (continuous slope)
    Y = yi[None, None, :]
    V = (R2[:, :, None] - (Y - C[:, :, None]) ** 2).astype(np.float32)   # (z, x, y)
    # wheel field -> approximate SDF (negative inside), smooth union with the hub body and the bearing boss
    gz_, gx_, gy_ = np.gradient(V, step)
    Sw = -V / np.maximum(np.sqrt(gz_ * gz_ + gx_ * gx_ + gy_ * gy_), 1e-3); del gz_, gx_, gy_
    ZI, XI = np.meshgrid(zi, xi, indexing='ij')
    Sh = np.empty_like(Sw)
    for k, y in enumerate(yi):
        s = 1.0 - (1.0 - HUB_TAPER) * sstep(-20.0, HUB_Y0, y)
        d2 = s * ndimage.map_coordinates(F['D2'], [(ZI / s - Z0) / G, (XI / s - X0) / G], order=3, cval=50.0)
        dy = max(HUB_Y0 - y, y - HUB_Y1)
        q0, q1 = d2 + HUB_R, dy + HUB_R
        hub = np.minimum(np.maximum(q0, q1), 0) + np.hypot(np.maximum(q0, 0), np.maximum(q1, 0)) - HUB_R
        r0, r1 = np.hypot(XI, ZI) - BOSS_R + BOSS_FIL, max(BOSS_Y - y, y - (HUB_Y0 + 20.0)) + BOSS_FIL
        boss = np.minimum(np.maximum(r0, r1), 0) + np.hypot(np.maximum(r0, 0), np.maximum(r1, 0)) - BOSS_FIL
        Sh[:, :, k] = smin(hub, boss, 6.0)
    S = smin(Sw, Sh, 6.0)
    V = np.pad(-S, 1, constant_values=-10.0)
    verts, faces, _, _ = measure.marching_cubes(V, 0.0, spacing=(step, step, step))
    verts -= step
    P = np.c_[verts[:, 1] + X0, verts[:, 2] + yi[0], verts[:, 0] + Z0]      # (x, y, z) mm
    faces = faces[:, ::-1].copy()
    return P, faces

def taubin(P, Fc, it=10, lam=0.5, mu=-0.53):
    n = len(P); e = np.r_[Fc[:, [0, 1]], Fc[:, [1, 2]], Fc[:, [2, 0]]]
    e = np.r_[e, e[:, ::-1]]
    A = sparse.csr_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(n, n)); A.data[:] = 1.0
    deg = np.asarray(A.sum(1)).ravel(); deg[deg == 0] = 1
    for _ in range(it):
        for f in (lam, mu):
            L = A @ P / deg[:, None] - P; P = P + f * L
    return P

def anchors(F):
    """switch anchors on the final surface (y_aft = c + r, y_fwd = c - r from the smoothed R2 / C fields): (x, z) from Fig. 21 (crop px),
       outward normal from the gradient"""
    def at(field, x, z):
        return float(ndimage.map_coordinates(field, [[(z - Z0) / G], [(x - X0) / G]], order=3)[0])
    def surf(x, z, side):
        r = math.sqrt(max(0.0, at(F['R2'], x, z))); c = at(F['C'], x, z)
        return c + r if side > 0 else c - r
    def nrm(x, z, side):
        e = 1.0; dx = (surf(x + e, z, side) - surf(x - e, z, side)) / (2 * e); dz = (surf(x, z + e, side) - surf(x, z - e, side)) / (2 * e)
        v = np.array([-dx, 1.0, -dz]) * side
        return [round(float(a), 4) for a in v / np.linalg.norm(v)]
    out = {}
    for name, (px, py), side in (('trim_block', (225.5, 176.0), 1), ('trim_screw_t', (260.0, 114.0), 1),
                                 ('trim_screw_b', (201.0, 242.0), 1), ('ap_disc', (339.0, 196.0), 1), ('ptt', (310.0, 266.0), 1),
                                 ('knob_btn', (1125.0, 242.0), 1), ('tcs', (290.0, 230.0), -1)):
        x, z = px2mm(px, py)
        out[name] = dict(x=round(x, 2), z=round(z, 2), y=round(surf(x, z, side), 2), n=nrm(x, z, side))
    # in-plane directions of the switch block (Fig. 21 top edge (190, 92) -> (312, 142), outboard -> inboard)
    a = math.atan2((142 - 92) / PXMM, (312 - 190) / PXMM)
    out['trim_block']['ex'] = [round(math.cos(a), 4), 0.0, round(math.sin(a), 4)]       # block 'x' (outboard, up) in local (x, y, z)
    out['trim_block']['size'] = [33.0, 33.0]
    out['ap_disc']['r'] = 5.4; out['ptt']['semi'] = [9.6, 7.7]; out['knob_btn']['r'] = 7.5
    out['ptt']['rot_deg'] = 35.0
    return out

def main():
    od = sys.argv[1] if len(sys.argv) > 1 else HERE
    F = fields()
    P, Fc = surface(F)
    P = taubin(P, Fc)
    q = np.round(P * 100).astype(np.int16)
    np.savez_compressed(os.path.join(od, 'yoke_mesh.npz'), v=q, f=Fc.astype(np.int32))
    A = anchors(F)
    ys, xs_ = np.nonzero(F['M'])
    info = dict(verts=len(P), faces=len(Fc), bbox=[[float(P[:, i].min()), float(P[:, i].max())] for i in range(3)],
                pad=[[round(a, 2), round(b, 2)] for a, b in F['pad']], pad_y=Y_PAD, anchors=A)
    json.dump(info, open(os.path.join(od, 'yoke_parts.json'), 'w'), indent=1)
    print(json.dumps({k: info[k] for k in ('verts', 'faces', 'bbox')}), json.dumps(A))
    if '--preview' in sys.argv:
        np.save(os.path.join(od, '_P.npy'), P); np.save(os.path.join(od, '_F.npy'), Fc)
        import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
        fig, ax = plt.subplots(1, 3, figsize=(18, 5))
        for a, (k, t) in zip(ax, (('aft', 'aft half depth'), ('fwd', 'fwd half depth'), ('ht', 'inflation'))):
            im = a.imshow(np.where(F['M'], F[k], np.nan), origin='lower', extent=(X0, X1, Z0, Z1), cmap='viridis'); a.set_title(t)
            a.plot(F['pad'][:, 0], F['pad'][:, 1], 'r-', lw=0.8); plt.colorbar(im, ax=a)
        fig.savefig(os.path.join(od, '_fields.png'), dpi=80)

if __name__ == '__main__':
    main()
