# Memphis '98 house livery r5 -> real albedo maps (FUS / TAIL / NAC, 4096) in the deployed UV layout (2026-11-12).
#   python3 memphis_bake.py <FUS|TAIL|NAC|all> <out dir>
# Inputs: set_<K>.npz (dump_sets.py on the deployed v1.53 Exterior.gltf) + /tmp/claude-0/tl_<K>_{pos,nrm,tid,cfl} (rast.c), the deployed
# base albedo in/texture__DO328_<K>_ALBD.PNG, the r5 design (lv4lib / lv4_designs: MEMPHIS2).
# Per texel (world position P = BL / STA / WL, normal):
#   1 design base colour = side projection of the r5 canvases (band, squiggle edge + pink / teal lines; fin teal; nacelle grape), as
#     approved in the concept renders;
#   2 confetti = surface decals in each texel's tangent plane (no smear on the belly, keel or nacelles), random, seeded;
#   3 overlay = titles / SIMULATIONS / REG box / fin SC / nacelle intake ring from the r5 canvases (titles keep the shoulder correction);
#   4 kept from the base map: everything that is not plain white paint (markings, placards, walkways, primer, dark parts), gear bays,
#     inward-facing faces (door / cowl insides, inlet duct), HT + elevators + tabs + de-ice boots, flap pieces in the NAC set;
#     white paint gets the design colour times the base paint's own shading (panel / AO variation kept).
import sys, os, math, random, time, json
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
from scipy.spatial import cKDTree
sys.path.insert(0, '/home/claude/do328/livery4')
import lv4lib as L
import lv4_designs as LD
from lv4_designs import GRAPE, PINK, MYEL, TEAL, WHITE

N = 4096; T0 = time.time()
def log(*a): print('[%6.1f s]' % (time.time() - T0), *a, flush=True)
def s2l(c): c = np.asarray(c, np.float32) / 255.0; return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
def l2s(c): c = np.clip(c, 0, 1); return np.where(c <= 0.0031308, c * 12.92, 1.055 * np.power(c, 1 / 2.4) - 0.055)

# ------------------------------------------------------------------ r5 canvases (base RGB + overlay RGBA), per side
def rgba_sheet(side):
    sh = L.Sheet(side, (0, 0, 0)); sh.im = Image.new('RGBA', (L.W2, L.H2), (0, 0, 0, 0)); sh.d = ImageDraw.Draw(sh.im)
    def paste(layer, s, w, anchor='mm', _sh=sh):
        if _sh.side == 'RH': layer = layer.transpose(Image.FLIP_LEFT_RIGHT)
        lw, lh = layer.size; x0 = int(round(L.X(s) - lw / 2)); y0 = int(round(L.Yp(w) - lh / 2))
        _sh.im.alpha_composite(layer, (max(0, x0), max(0, y0)), (max(0, -x0), max(0, -y0)))
    sh.paste = paste; return sh

def canvases(side):
    fus = L.Sheet(side, WHITE); fin = L.Sheet(side, TEAL); nac = L.Sheet(side, GRAPE)
    edge = LD._wv(LD.ME_BASE, 0.07, 1.10); band = [tuple(p) for p in edge] + [(23.5, 0.3), (1.3, 0.3)]
    fus.poly(band, fill=GRAPE)
    fus.line(L.offset(edge, -0.12), PINK, 0.05)
    fus.line(L.offset(LD._wv(LD.ME_BASE, 0.05, 0.55, 1.3), -0.25), TEAL, 0.022)
    bandm = LD.poly_mask(band)
    fo = rgba_sheet(side); io = rgba_sheet(side); no = rgba_sheet(side)
    T = L.text_layer('SHORT CALL', 0.44, L.F_IBI, GRAPE, track_m=0.01, xscale=1.0, shadow=(0.04, 0.04, PINK))
    cT = 12.47 + T.size[0] * L.S2 / 2
    Ls, wm = LD.shoulder_layer(T, 3.31); fo.paste(Ls, cT, wm)
    Ss, wm2 = LD.shoulder_layer(L.text_layer('SIMULATIONS', 0.15, L.F_IXBI, TEAL, track_m=0.10), 3.035); fo.paste(Ss, cT, wm2)
    LD.reg_box(fo, 19.2, 3.18, GRAPE)
    io.paste(L.text_layer('SC', 1.30, L.F_IBI, WHITE, xscale=1.05, shadow=(0.08, 0.08, GRAPE)), 20.95, 5.55)
    no.rect(7.18, 1.5, 7.30, 4.0, fill=PINK + (255,))
    return {'FUS': (fus.im, fo.im, bandm), 'TAIL': (fin.im, io.im, None), 'NAC': (nac.im, no.im, None)}

def sample(img, sta, wl, order=1):
    a = np.asarray(img).astype(np.float32); x = (sta - L.Y0) / L.S2; y = (L.Z1 - wl) / L.S2
    return np.stack([ndimage.map_coordinates(a[..., c], [y, x], order=order, mode='nearest') for c in range(a.shape[2])], -1)

# ------------------------------------------------------------------ confetti decals in the tangent plane
def sd_seg(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay; t = np.clip(((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy + 1e-12), 0, 1)
    return np.hypot(px - ax - t * dx, py - ay - t * dy)
def sd_poly(px, py, pts):
    d = np.full(px.shape, 1e9)
    for (ax, ay), (bx, by) in zip(pts[:-1], pts[1:]): d = np.minimum(d, sd_seg(px, py, ax, ay, bx, by))
    return d
def sd_tri(px, py, V):
    s = np.full(px.shape, -1e9)
    cx, cy = np.mean(V, 0)
    for i in range(3):
        ax, ay = V[i]; bx, by = V[(i + 1) % 3]; nx, ny = by - ay, -(bx - ax); n = math.hypot(nx, ny); nx, ny = nx / n, ny / n
        if (cx - ax) * nx + (cy - ay) * ny > 0: nx, ny = -nx, -ny
        s = np.maximum(s, (px - ax) * nx + (py - ay) * ny)
    return s
def shape_alpha(u, v, kind, sz, rot, px=0.006):
    c_, s_ = math.cos(rot), math.sin(rot)
    if kind in ('tri', 'otri'):
        V = [(sz * math.cos(rot + k * 2.094), sz * math.sin(rot + k * 2.094)) for k in range(3)]
        d = sd_tri(u, v, V) if kind == 'tri' else np.abs(sd_tri(u, v, V)) - 0.011
    elif kind == 'squig':
        t = np.linspace(-1, 1, 40); P = [(x * sz * 1.6 * c_ - 0.045 * math.sin(x * 3 * math.pi) * s_, x * sz * 1.6 * s_ + 0.045 * math.sin(x * 3 * math.pi) * c_) for x in t]
        d = sd_poly(u, v, P) - 0.015
    elif kind == 'zig':
        P = []
        for k in range(6):
            a_ = (k / 5 - 0.5) * sz * 2.2; b_ = 0.06 if k % 2 else -0.06; P.append((a_ * c_ - b_ * s_, a_ * s_ + b_ * c_))
        d = sd_poly(u, v, P) - 0.014
    elif kind == 'dot': d = np.hypot(u, v) - sz * 0.35
    else: d = np.abs(np.hypot(u, v) - sz * 0.35) - 0.010
    return np.clip(0.5 - d / px, 0, 1)

def confetti(col, P, Nm, cand, cols, density, seed, smin, smax, mask_paint):
    """col (n,3) linear, P / Nm (n,3) texel positions / normals (BL, STA, WL), cand = texel ids allowed as centres,
    mask_paint = texel ids that may receive paint"""
    rng = random.Random(seed)
    if len(cand) == 0: return 0
    # area of the candidate surface ~ voxel count at 5 cm
    vox = np.unique(np.floor(P[cand] / 0.05).astype(np.int64), axis=0); area = len(vox) * 0.05 * 0.05 * 0.55
    n = int(area * density); tree_all = cKDTree(P[mask_paint]); picked = []
    order = np.array(cand); rs = np.random.default_rng(seed); rs.shuffle(order)
    for i in order:
        if len(picked) >= n: break
        p = P[i]
        if picked and np.min(np.linalg.norm(np.array(picked) - p, axis=1)) < 0.20: continue
        picked.append(p.copy())
        kr = rng.random(); kind = 'tri' if kr < 0.30 else 'otri' if kr < 0.45 else 'squig' if kr < 0.70 else 'zig' if kr < 0.85 else ('dot' if rng.random() < 0.5 else 'ring')
        sz = rng.uniform(smin, smax); rot = rng.uniform(0, 2 * math.pi); cl = s2l(rng.choice(cols))
        nrm = Nm[i] / (np.linalg.norm(Nm[i]) + 1e-9)
        e = np.array([0.0, 1.0, 0.0]); t1 = e - e.dot(nrm) * nrm
        if np.linalg.norm(t1) < 0.3: e = np.array([0.0, 0.0, 1.0]); t1 = e - e.dot(nrm) * nrm
        t1 /= np.linalg.norm(t1); t2 = np.cross(nrm, t1)
        idx = mask_paint[tree_all.query_ball_point(p, sz * 1.9 + 0.08)]
        if len(idx) == 0: continue
        idx = idx[(Nm[idx] @ nrm) > 0.25]
        d = P[idx] - p; u = d @ t1; v = d @ t2
        if np.sign(p[0]) < 0: u = -u                      # keep shapes reading the same way from either side
        a = shape_alpha(u, v, kind, sz, rot)[:, None]
        col[idx] = col[idx] * (1 - a) + cl[None, :] * a
    return len(picked)

# ------------------------------------------------------------------ one set
def bake(K, out):
    pos = np.fromfile('/tmp/claude-0/tl_%s_pos.f32' % K, np.float32).reshape(-1, 3)
    nrm = np.fromfile('/tmp/claude-0/tl_%s_nrm.f32' % K, np.float32).reshape(-1, 3)
    nrm /= np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-6)
    tid = np.fromfile('/tmp/claude-0/tl_%s_tid.i32' % K, np.int32); cov = tid >= 0
    Dz = np.load('set_%s.npz' % K); names = Dz['names']; part = Dz['PART']
    base_s = np.asarray(Image.open('in/texture__DO328_%s_ALBD.PNG' % K).convert('RGB')).reshape(-1, 3)
    base = s2l(base_s)
    ids = np.nonzero(cov)[0]; P = pos[ids]; Nm = nrm[ids]; pn = names[part[tid[ids]]]; del pos, nrm
    bl, sta, wl = P[:, 0], P[:, 1], P[:, 2]
    log(K, 'texels', len(ids))
    # where the livery applies
    if K == 'FUS':
        outward = (Nm[:, 0] * bl + Nm[:, 2] * (wl - 2.55)) > -0.02
        keep = np.char.startswith(pn.astype(str), 'bays_') | ~outward
    elif K == 'TAIL':
        htlike = (np.abs(bl) > 0.40) | ((wl > 7.42) & (np.abs(Nm[:, 2]) > 0.55))
        keep = htlike | np.isin(pn, ['EMP_Elevator_L', 'EMP_Elevator_R', 'EMP_ElevTab_L', 'EMP_ElevTab_R', 'tboot_00'])
    else:
        sg = np.sign(bl); sel = (sta > 8.0) & (sta < 9.5)
        cen = {s: (0.5 * (bl[sel & (sg == s)].min() + bl[sel & (sg == s)].max()), 0.5 * (wl[sel & (sg == s)].min() + wl[sel & (sg == s)].max())) for s in (-1, 1)}
        cb = np.where(sg > 0, cen[1][0], cen[-1][0]); cw = np.where(sg > 0, cen[1][1], cen[-1][1])
        outward = (Nm[:, 0] * (bl - cb) + Nm[:, 2] * (wl - cw)) > 0.0
        inner = np.char.find(pn.astype(str), 'Inner') >= 0
        pst = pn.astype(str); keep = ~outward | inner | np.logical_or.reduce([np.char.startswith(pst, k) for k in ('NAC_DoorRFrames', 'NAC_DoorLFrames', 'NAC_CowlRod', 'WING_')])
        log('nacelle centres', {k: tuple(round(x, 3) for x in v) for k, v in cen.items()})
    # plain white paint in the base map gets the livery; markings / dark / coloured texels stay as they are
    bs = base_s[ids].astype(np.float32); mx = bs.max(1); mn = bs.min(1); lum = bs.mean(1); sat = (mx - mn) / np.maximum(mx, 1)
    def sstep(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
    wpaint = sstep(140, 175, lum) * (1 - sstep(0.08, 0.16, sat)) * (~keep)
    ref = s2l(np.median(bs[(lum > 200) & (sat < 0.06)], axis=0))
    shade = np.clip(base[ids] / ref[None, :], 0.45, 1.06).mean(1, keepdims=True)
    # design per side
    col = np.zeros((len(ids), 3), np.float32); cvs = {s: canvases(s) for s in ('LH', 'RH')}
    lh = bl >= 0
    inband = np.zeros(len(ids), bool)
    for s, m in (('LH', lh), ('RH', ~lh)):
        bimg, oimg, bandm = cvs[s][K]
        col[m] = s2l(sample(bimg, sta[m], wl[m]))
        if bandm is not None:
            inband[m] = ndimage.map_coordinates(bandm.astype(np.float32), [(L.Z1 - wl[m]) / L.S2, (sta[m] - L.Y0) / L.S2], order=0, mode='nearest') > 0.5
    log('base design')
    paintable = np.nonzero(wpaint > 0.01)[0]
    if K == 'FUS':
        # centres 0.10 m inside the band, not in the radome tip; paint only band texels
        eroded = {}
        for s in ('LH', 'RH'):
            eroded[s] = ndimage.binary_erosion(cvs[s]['FUS'][2], iterations=int(L.M(0.10)))
        cin = np.zeros(len(ids), bool)
        for s, m in (('LH', lh), ('RH', ~lh)):
            cin[m] = ndimage.map_coordinates(eroded[s].astype(np.float32), [(L.Z1 - wl[m]) / L.S2, (sta[m] - L.Y0) / L.S2], order=0, mode='nearest') > 0.5
        cand = np.nonzero(cin & (wpaint > 0.5) & (sta > 2.2))[0]; mp = np.nonzero(inband & (wpaint > 0.01))[0]
        n = confetti(col, P, Nm, cand, [MYEL, TEAL, PINK, WHITE], 5.0, 11, 0.09, 0.22, mp)
    elif K == 'TAIL':
        cand = np.nonzero((wpaint > 0.5) & (wl > 3.75) & (wl < 7.55))[0]
        n = confetti(col, P, Nm, cand, [PINK, MYEL, GRAPE, WHITE], 4.0, 5, 0.11, 0.26, paintable)
    else:
        cand = np.nonzero((wpaint > 0.5) & (sta > 7.45))[0]
        n = confetti(col, P, Nm, cand, [MYEL, TEAL, PINK, WHITE], 6.0, 3, 0.09, 0.22, paintable)
    log('confetti', n)
    for s, m in (('LH', lh), ('RH', ~lh)):
        o = sample(cvs[s][K][1], sta[m], wl[m]) / 255.0; a = o[:, 3:4]
        col[m] = col[m] * (1 - a) + s2l(o[:, :3] * 255.0) * a
    log('overlay')
    final = base; wp = wpaint[:, None].astype(np.float32)
    final[ids] = base[ids] * (1 - wp) + (col * shade.astype(np.float32)) * wp; del col
    img = (l2s(final) * 255 + 0.5).astype(np.uint8).reshape(N, N, 3)
    # gutter: spread covered colours 8 px into the empty texels so mip levels don't bleed the old paint in
    c2 = cov.reshape(N, N); d, (iy, ix) = ndimage.distance_transform_edt(~c2, return_indices=True)
    g = (~c2) & (d <= 8); img[g] = img[iy[g], ix[g]]
    Image.fromarray(img).save(os.path.join(out, 'DO328_%s_ALBD.PNG' % K), optimize=False)
    Image.fromarray(img).resize((1024, 1024), Image.LANCZOS).save(os.path.join(out, '_prev_%s.jpg' % K), quality=88)
    log(K, 'saved', 'painted texels', int((wpaint > 0.5).sum()), 'kept', int((wpaint <= 0.5).sum()))

if __name__ == '__main__':
    a = sys.argv[1]; out = sys.argv[2]; os.makedirs(out, exist_ok=True)
    for K in (('FUS', 'TAIL', 'NAC') if a == 'all' else [a]): bake(K, out)
