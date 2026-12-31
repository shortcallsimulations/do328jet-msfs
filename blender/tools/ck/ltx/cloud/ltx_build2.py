# LTX (lettering to texture) step 2, cloud (2026-10-22; the author: "remove the text as a mesh on the autopilot panel and reapply it as a
# texture. That way we don't get the illegible text problem in the sim").
# The panel lettering is mesh glyphs (legend_lib); thin strokes go sub-pixel from the seat and shimmer (no mip filtering on geometry).
# This rasterises the EXISTING glyph faces (same shapes, same sizes - nothing re-typeset) into an atlas at PXMM texels / mm and plans one
# textured quad per label on the same plane:
#   <TAG>_ALBD.png  RGBA: RGB = the lettering colour everywhere (no dark fringes in the mips), A = coverage (4x4 supersampled)
#   <TAG>_EMIS.png  RGB = coverage (the integral-lighting mask; the colour comes from the ILT emissive factor)
#   <TAG>_plan.json per object: lettering faces to remove (count + materials), quads (local corners, uv corners)
#   python3 ltx_build.py <dump.npz> <out_dir> <TAG> <matmap.json> [pxmm=20] [width=2048]
#   matmap: {source material: {"mat": LTX material name, "ilt": "CIRCUIT,COLOUR" or null, "srgb": [r, g, b] (0-255, optional)}}
import sys, os, json, math, numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ltx_cluster import load, clusters, frame_for
NPZ, OUT, TAG, MM = sys.argv[1], sys.argv[2], sys.argv[3], json.load(open(sys.argv[4]))
PXMM = float(sys.argv[5]) if len(sys.argv) > 5 else 20.0; W = int(sys.argv[6]) if len(sys.argv) > 6 else 2048
SS = 4; MARGIN = 0.00025; PAD = 6
LIFT = float(os.environ.get('LTX_LIFT_MM', '0.48')) / 1000.0   # v0.95 lesson: quads >= 0.5 mm off the surface (glyph plane is ~0.02-0.06 mm up)
def srgb(lin): return [int(round(255 * (12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055))) for c in lin[:3]]
import os; os.makedirs(OUT, exist_ok=True)
DROP = MM.pop('_drop', [])            # [{"obj": name, "at_mm": [x0, y0], "tol": mm}] - wordmarks removed, not textured (no real
                                      # manufacturer names / logos - the author's standing rule)
V, F, FO, FM, J = load(NPZ); CL = [c for c in clusters(V, F, FO, FM) if c['mat'] in MM]      # only the materials in the map
def _is_drop(c):
    for d in DROP:
        if J['objects'][c['obj']]['name'] == d['obj'] and abs(c['box'][0] * 1000 - d['at_mm'][0]) <= d.get('tol', 1.0) and abs(c['box'][2] * 1000 - d['at_mm'][1]) <= d.get('tol', 1.0): return True
    return False
DROPPED = [c for c in CL if _is_drop(c)]; CL = [c for c in CL if not _is_drop(c)]
# one facing per object: the majority normal (single faces wound the other way are flipped to it)
for k in set(c['obj'] for c in CL):
    cs = [c for c in CL if c['obj'] == k]; ref = sum(c['n'] * len(c['faces']) for c in cs); ref /= np.linalg.norm(ref)
    for c in cs:
        n = ref if abs(c['n'] @ ref) > 0.999 else (c['n'] if c['n'] @ ref > 0 else -c['n'])
        u, v, n = frame_for(n); P = V[np.unique(np.concatenate([F[f][F[f] >= 0] for f in c['faces']]))]
        c['n'] = n; c['d'] = float((P @ n).max()); c['box'] = [(P @ u).min(), (P @ u).max(), (P @ v).min(), (P @ v).max()]   # outermost point (curved cards)
tiles = []
STRETCH_MIN = 0.008; STRETCH_LEN = 2.0                      # solid straight strips (rule lines) longer than 8 mm: a 2 mm tile stretched along them
def _farea(fi, u, v):
    P = V[F[fi][F[fi] >= 0]]; x = P @ u; y = P @ v
    return 0.5 * abs(np.dot(x, np.roll(y, 1)) - np.dot(y, np.roll(x, 1)))
for c in CL:
    u, v, n = frame_for(c['n']); x0, x1, y0, y1 = c['box']
    bw, bh = x1 - x0, y1 - y0; cov = sum(_farea(f, u, v) for f in c['faces']) / max(bw * bh, 1e-12)
    c['stretch'] = None
    if cov > 0.9 and max(bw, bh) > STRETCH_MIN and min(bw, bh) < 0.25 * max(bw, bh):
        c['stretch'] = 'x' if bw >= bh else 'y'
    if c['stretch'] == 'x': y0 -= MARGIN; y1 += MARGIN
    elif c['stretch'] == 'y': x0 -= MARGIN; x1 += MARGIN
    else: x0 -= MARGIN; x1 += MARGIN; y0 -= MARGIN; y1 += MARGIN
    tw = int(math.ceil((x1 - x0) * 1000 * PXMM)); th = int(math.ceil((y1 - y0) * 1000 * PXMM))
    if c['stretch'] == 'x': tw = int(STRETCH_LEN * PXMM)
    if c['stretch'] == 'y': th = int(STRETCH_LEN * PXMM)
    big = Image.new('L', (tw * SS, th * SS), 0); dr = ImageDraw.Draw(big); s = 1000 * PXMM * SS
    if c['stretch'] == 'x':
        bx = c['box']; dr.rectangle([0, (y1 - bx[3]) * s, tw * SS, (y1 - bx[2]) * s], fill=255)
    elif c['stretch'] == 'y':
        bx = c['box']; dr.rectangle([(bx[0] - x0) * s, 0, (bx[1] - x0) * s, th * SS], fill=255)
    else:
        for fi in c['faces']:
            P = V[F[fi][F[fi] >= 0]]; xs = P @ u; ys = P @ v
            dr.polygon([((x - x0) * s, (y1 - y) * s) for x, y in zip(xs, ys)], fill=255)
    a = np.asarray(big.resize((tw, th), Image.BOX))
    planar = float(np.abs(V[np.unique(np.concatenate([F[f][F[f] >= 0] for f in c['faces']]))] @ n - c['d']).max())
    mm = MM[c['mat']]; col = mm.get('srgb') or srgb(J['materials'][c['mat']]['diffuse'])
    c.update(u=u, v=v, rect=[x0, x1, y0, y1], tile=a, planar_mm=planar * 1000, col=tuple(col), lmat=mm['mat'])
# objects with any non-flat lettering (small 3D marks, curved cards) keep ALL their lettering as mesh - a flat quad cannot follow them
KEEP = sorted({J['objects'][c['obj']]['name'] for c in CL if c['planar_mm'] > 0.05})
CL = [c for c in CL if J['objects'][c['obj']]['name'] not in KEEP]; DROPPED = [c for c in DROPPED if J['objects'][c['obj']]['name'] not in KEEP]
# de-duplicate identical tiles (L / R twins)
uniq = []; ucol = []
for c in CL:
    for i, t in enumerate(uniq):
        if t.shape == c['tile'].shape and np.array_equal(t, c['tile']) and ucol[i] == c['col']: c['tid'] = i; break
    else: c['tid'] = len(uniq); uniq.append(c['tile']); ucol.append(c['col'])
# shelf packing
wide = [i for i in range(len(uniq)) if uniq[i].shape[1] + 2 * PAD > W]
if wide: raise SystemExit('tiles wider than the atlas: %s px' % [uniq[i].shape[1] for i in wide])
order = sorted(range(len(uniq)), key=lambda i: -uniq[i].shape[0]); pos = {}; x = PAD; y = PAD; rowh = 0
for i in order:
    h, w = uniq[i].shape
    if x + w + PAD > W: x = PAD; y += rowh + PAD; rowh = 0
    pos[i] = (x, y); x += w + PAD; rowh = max(rowh, h)
H = 1 << max(7, int(math.ceil(math.log2(y + rowh + PAD))))
A = np.zeros((H, W), np.uint8); RGB = np.zeros((H, W, 3), np.uint8); own = np.zeros((H, W), bool)
for i, (px, py) in pos.items():
    h, w = uniq[i].shape; A[py:py + h, px:px + w] = uniq[i]; RGB[py:py + h, px:px + w] = ucol[i]; own[py:py + h, px:px + w] = True
from scipy.ndimage import distance_transform_edt                 # colour bleeds into the gaps (no fringes from the padding in the mips)
_, (iy, ix) = distance_transform_edt(~own, return_indices=True); RGB = RGB[iy, ix]
alb = np.dstack([RGB, A])
Image.fromarray(alb, 'RGBA').save(os.path.join(OUT, 'DO328_LTX_%s_ALBD.png' % TAG))
Image.fromarray(np.dstack([A, A, A]), 'RGB').save(os.path.join(OUT, 'DO328_LTX_%s_EMIS.png' % TAG))
# plan
plan = {'tag': TAG, 'pxmm': PXMM, 'lift_mm': LIFT * 1000, 'atlas': [W, H], 'albd': 'DO328_LTX_%s_ALBD.PNG' % TAG, 'emis': 'DO328_LTX_%s_EMIS.PNG' % TAG,
        'margin_mm': MARGIN * 1000, 'objects': {}, 'materials': {v['mat']: {'ilt': v.get('ilt'), 'lit': v.get('lit')} for v in MM.values()}}
for c in CL:
    o = J['objects'][c['obj']]['name']; e = plan['objects'].setdefault(o, {'faces': 0, 'mats': [], 'quads': []})
    e['faces'] += len(c['faces'])
    if c['mat'] not in e['mats']: e['mats'].append(c['mat'])
    x0, x1, y0, y1 = c['rect']; u, v, n = c['u'], c['v'], c['n']
    cor = [u * xx + v * yy + n * (c['d'] + LIFT) for xx, yy in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    px, py = pos[c['tid']]; h, w = uniq[c['tid']].shape
    uv = [((px + qx) / W, 1.0 - (py + qy) / H) for qx, qy in ((0, h), (w, h), (w, 0), (0, 0))]
    e['quads'].append({'corners': [list(map(float, p)) for p in cor], 'uv': uv, 'size_mm': [round((x1 - x0) * 1000, 2), round((y1 - y0) * 1000, 2)], 'mat': c['lmat'], 'stretch': c['stretch'],
                       'tile': c['tid'], 'planar_mm': round(c['planar_mm'], 4), 'normal': [round(float(t), 4) for t in n]})
for c in DROPPED:
    o = J['objects'][c['obj']]['name']; e = plan['objects'].setdefault(o, {'faces': 0, 'mats': [], 'quads': []})
    e['faces'] += len(c['faces']); e.setdefault('dropped', []).append({'faces': len(c['faces']), 'at_mm': [round(c['box'][0] * 1000, 1), round(c['box'][2] * 1000, 1)]})
    if c['mat'] not in e['mats']: e['mats'].append(c['mat'])
plan['dropped'] = len(DROPPED); plan['kept_mesh'] = KEEP
json.dump(plan, open(os.path.join(OUT, 'DO328_LTX_%s_plan.json' % TAG), 'w'), indent=1)
used = sum(t.size for t in uniq)
print('stretched', sum(1 for c in CL if c['stretch']), 'clusters', len(CL), 'unique tiles', len(uniq), 'atlas', W, 'x', H, 'fill %.0f %%' % (100.0 * used / (W * H)),
      'max planar dev mm %.4f' % max(c['planar_mm'] for c in CL), 'faces', sum(len(c['faces']) for c in CL), 'kept as mesh', KEEP)
