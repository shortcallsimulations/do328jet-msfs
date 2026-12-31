"""zf3 r4: hatch-outline clean-up of the FUSELAGE texture set (cloud, post-process of the Painter export).
For every hatch (door outer faces + the skin ring around its cut-out):
  - BAND (texels within BAND_MM of the hatch boundary in 3D): inpainted from the surrounding texels of the same region (door / skin)
    -> the baked 1-texel joint lines at the hatch edge go; the real gap in the geometry draws the outline.
  - r2: the painted joint lines also run 15 - 35 mm INSIDE the door islands (old 2D hatch outlines from the skin joint map, not where
    the hatches were finally cut) -> the whole door island: normal map flat; albedo / ORM masked 7x7 median + Gaussian (removes 1-2
    texel lines, keeps the large AO / paint gradients).  Skin side: band inpaint only.
  - r3: the AO (and the albedo, which carries it) also holds GHOSTS of the hatches - dark blocks / grey boxes next to and on the doors
    (shadows of hatches baked in another position).  Door islands: albedo + ORM -> the door's median (uniform panel).  Skin around the
    hatch: albedo + ORM inpainted over SKIN_MM (100 mm) from the skin beyond it, then smoothed; normal map: BAND_MM band only.
  - r4: door texels within KEEP_MM (35 mm) of the hydraulic doors' vent triangles keep their original values (the painted triangle
    hides the stair-step edge of the vent faces; r3's uniform door showed it).  usage + [vent_pts.npz]
  - UV padding (texels outside every FUSELAGE triangle within PAD_PX of a band texel) takes the nearest cleaned value (mip bleed).
usage: python3 clean_hatch_tex.py <hatch_dump.npz> <fus_uv_tris.npz> <in_dir> <out_dir> [band_mm] [sigma]
"""
import numpy as np, sys, os, json, hashlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from zf3tex import raster_tris, texel_dist, occupancy
from scipy import ndimage
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
DUMP, ALLT, IN, OUT = sys.argv[1:5]; BAND_MM = float(sys.argv[5]) if len(sys.argv) > 5 else 15.0; SKIN_MM = float(sys.argv[6]) if len(sys.argv) > 6 else 100.0; SIG = 0.9
VENT = dict(np.load(sys.argv[7])) if len(sys.argv) > 7 else {}; KEEP_MM = 35.0
os.makedirs(OUT, exist_ok=True)
D = np.load(DUMP); TALL = np.load(ALLT)['T']
HATCH = sorted(set(k.split('|')[0] for k in D.files) - {'DOOR_Refuel_R', 'FUS_ExtPwrDoor', 'FUS_DocHatch'})   # those three: no lines in their maps
MAPS = [('DO328_FUS_NORM.PNG', 'nrm'), ('DO328_FUS_ALBD.PNG', 'col'), ('DO328_FUS_COMP.PNG', 'col')]
rep = {'band_mm': BAND_MM, 'skin_mm': SKIN_MM, 'hatches': HATCH, 'maps': {}}
occ_cache = {}
for fn, kind in MAPS:
    im = Image.open(os.path.join(IN, fn)); mode = im.mode; A8 = np.array(im.convert('RGB'), dtype=np.uint8); del im; H, W, _ = A8.shape
    if W not in occ_cache: occ_cache[W] = occupancy(TALL, W, H)
    OCC = occ_cache[W]
    px_per_mm_note = {}
    B8 = A8.copy(); changed = np.zeros((H, W), bool)
    PAD_PX = 3 if W >= 8192 else 2
    for h in HATCH:
        bnd = D[h + '|bnd']
        regs = [('door', D[h + '|dT'], D[h + '|dX'])] + [('skin', D[k], D[k.replace('|sT|', '|sX|')]) for k in D.files if k.startswith(h + '|sT|')]
        for rn, T, X in regs:
            idx, xyz = raster_tris(T, X, W, H, pad=0.7); u, d = texel_dist(idx, xyz, bnd)
            keepv = np.zeros(len(u), bool)
            if rn == 'door' and (h + '|vent') in VENT:
                from scipy.spatial import cKDTree
                dv, _ = cKDTree(VENT[h + '|vent']).query(xyz); o_ = np.lexsort((dv, idx)); iu, fi = np.unique(idx[o_], return_index=True)
                keepv = dv[o_][fi] * 1000 < KEEP_MM
            ys, xs = np.divmod(u, W)
            y0, y1, x0, x1 = ys.min() - 8, ys.max() + 9, xs.min() - 8, xs.max() + 9
            y0, x0 = max(y0, 0), max(x0, 0); y1, x1 = min(y1, H), min(x1, W)
            R = np.zeros((y1 - y0, x1 - x0), bool); R[ys - y0, xs - x0] = True
            DM = np.full(R.shape, 1e9, np.float32); DM[ys - y0, xs - x0] = d * 1000
            band = R & (DM < (BAND_MM if (kind == 'nrm' or rn == 'door') else SKIN_MM)); known = R & ~band
            KV = np.zeros(R.shape, bool); KV[ys[keepv] - y0, xs[keepv] - x0] = True
            win = B8[y0:y1, x0:x1].astype(np.float32)
            if rn == 'door':
                if kind == 'nrm':
                    win[R] = (128.0, 128.0, 255.0)
                else:
                    med = np.median(win[R], axis=0); win[R] = med                     # uniform panel (no ghost AO / lines)
                band = R & ~KV; known = np.zeros_like(R)                           # whole door island replaced (except next to the vent)
                if KV.any(): win[KV] = B8[y0:y1, x0:x1][KV]
            # inpaint the band from known texels of this region (8-neighbour averaging, grown inwards)
            K = known.copy(); todo = (band.copy() if rn == 'skin' else np.zeros_like(band)); it = 0
            k8 = np.ones((3, 3), np.float32)
            while todo.any() and it < 400:
                kf = K.astype(np.float32); cnt = ndimage.convolve(kf, k8, mode='constant')
                front = todo & (cnt > 0)
                if not front.any(): break
                for c in range(3):
                    s = ndimage.convolve(win[..., c] * kf, k8, mode='constant'); win[..., c] = np.where(front, s / np.maximum(cnt, 1), win[..., c])
                K |= front; todo &= ~front; it += 1
            if rn == 'skin' and kind != 'nrm' and band.any():                     # smooth the onion-peel fill inside the ring
                for _ in range(3):
                    m = (band | known).astype(np.float32); g = ndimage.gaussian_filter(m, 1.5)
                    for c in range(3):
                        v = ndimage.gaussian_filter(win[..., c] * m, 1.5); win[..., c] = np.where(band & (g > 1e-3), v / np.maximum(g, 1e-3), win[..., c])
            # UV padding next to the band (not inside any FUSELAGE triangle): nearest cleaned value
            occw = OCC[y0:y1, x0:x1]
            near = ndimage.binary_dilation(band, iterations=PAD_PX) & ~occw & ~R
            if near.any():
                src = band & ~todo
                if src.any():
                    _, (iy, ix) = ndimage.distance_transform_edt(~src, return_indices=True)
                    win[near] = win[iy[near], ix[near]]
            if kind == 'nrm':
                v = win / 127.5 - 1.0; n = np.linalg.norm(v, axis=2, keepdims=True); v = v / np.maximum(n, 1e-6); win = np.clip((v + 1) * 127.5, 0, 255)
            mod = band | near
            Bw = B8[y0:y1, x0:x1]; Bw[mod] = np.clip(np.rint(win[mod]), 0, 255).astype(np.uint8); changed[y0:y1, x0:x1] |= mod
            px_per_mm_note[h + ':' + rn] = {'texels': int(R.sum()), 'band': int(band.sum()), 'kept_vent': int(KV.sum()), 'pad': int(near.sum()), 'left_unfilled': int(todo.sum()), 'iters': it}
    outside = int(np.count_nonzero(np.any(B8 != A8, axis=2) & ~changed))
    del A8
    Image.fromarray(B8, 'RGB').save(os.path.join(OUT, fn), optimize=False)
    del B8
    md5 = hashlib.md5(open(os.path.join(OUT, fn), 'rb').read()).hexdigest()
    rep['maps'][fn] = {'size': [W, H], 'mode_in': mode, 'texels_changed': int(changed.sum()), 'texels_differing_outside_mask': int(outside), 'md5': md5, 'regions': px_per_mm_note}
    print(fn, W, 'changed', int(changed.sum()), 'differing outside mask', int(outside), md5, flush=True)
json.dump(rep, open(os.path.join(OUT, 'clean_report.json'), 'w'), indent=1)
