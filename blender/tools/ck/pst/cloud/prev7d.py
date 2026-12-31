# cloud preview of the r7d sill (foot + sweep + deco) in the r7c scene (old sill objects swapped out)
import numpy as np, json, sys
sys.path.insert(0, '/home/claude/do328/ns'); sys.path.insert(0, '/home/claude/do328/photosolve/sw'); sys.path.insert(0, '/home/claude/do328/pst')
import idview, rast
from PIL import Image, ImageDraw
R = sys.argv[3] if len(sys.argv) > 3 else '/home/claude/do328/pst/r7d'
Z = np.load('/mnt/user-data/uploads/do328jet/blender/review/pst_r7d3/dump.npz'); J = json.load(open('/mnt/user-data/uploads/do328jet/blender/review/pst_r7d3/dump.json'))
T = Z['tris'].astype(float); OID = Z['oid'].copy(); NAMES = list(J['objects'])
drop = [NAMES.index(n) for n in ('CKPT_WinSill_L', 'CKPT_WinSillDeco_L') if n in NAMES]
k = ~np.isin(OID, drop); T = T[k]; OID = OID[k]
import os
if os.environ.get('GSCUT'):
    gi = NAMES.index('CKPT_GSCloseout_L'); c = T.mean(1)
    kk = (OID == gi) & (c[:, 1] > float(os.environ['GSCUT'])) & (c[:, 2] < 2.835)
    print('gs cut', int(kk.sum())); T = T[~kk]; OID = OID[~kk]
def tris_of(V, F):
    out = []
    for f in F:
        f = list(dict.fromkeys(int(i) for i in f if int(i) >= 0))
        for j in range(1, len(f) - 1): out.append([V[f[0]], V[f[j]], V[f[j + 1]]])
    return np.array(out)
fd = np.load(R + '/foot_L.npz'); sd = np.load(R + '/sweep_L.npz'); dd = np.load(R + '/deco_L.npz')
new = [('NEW_Foot', tris_of(fd['V'], fd['F'])), ('NEW_Sweep', tris_of(sd['V'], sd['F']))]
DT = tris_of(dd['V'], dd['F']); DM = np.repeat(dd['M'], [len(list(dict.fromkeys(f))) - 2 for f in dd['F']])
new += [('NEW_DecoRim', DT[DM == 0]), ('NEW_Vent', DT[DM == 1])]
for n, tr in new: NAMES.append(n); T = np.concatenate([T, tr]); OID = np.concatenate([OID, np.full(len(tr), len(NAMES) - 1)])
V = json.load(open('/home/claude/do328/photosolve/post/pst_views2.json'))
HL = {'NEW_Foot': (215, 215, 205), 'NEW_Sweep': (200, 200, 215), 'NEW_DecoRim': (230, 230, 230), 'NEW_Vent': (25, 28, 35), 'CKPT_WFSideWin_L': (255, 40, 40),
      'CKPT_WFSideWinSeal_L': (255, 160, 0), 'CKPT_SidePanel_L': (40, 120, 255), 'CKPT_GSCloseout_L': (0, 220, 120), 'CKPT_Liner': (200, 0, 200),
      'CKPT_APost_L': (150, 150, 110), 'CKPT_StowDoor_L': (0, 200, 220), 'GLASS_Cockpit': (170, 230, 170)}
def view(k, out, W=800, H=550):
    C, Tg, fov = V[k]['look']; c = idview.look_cam(C, Tg, fov, W, H)
    keep = np.array([not NAMES[o].startswith(idview.EXCL) for o in OID]) & (T.mean(1)[:, 0] > 0)
    cols = np.full((len(T), 3), 0.45)
    for n, col in HL.items():
        if n in NAMES: cols[OID == NAMES.index(n)] = np.array(col) / 255
    r = rast.render(c, T, cols, OID, keep, supersample=1); E = rast.edges(r, crease_deg=35)
    img = (r['rgb'] * 255).astype(np.uint8); img[E] = (img[E] * 0.55).astype(np.uint8)
    im = Image.fromarray(img); d = ImageDraw.Draw(im); i = 0
    for n, col in HL.items():
        if n in NAMES and (r['oid'] == NAMES.index(n)).sum() > 50:
            d.rectangle([5, 5 + i * 15, 17, 16 + i * 15], fill=col, outline=(255, 255, 255)); d.text((22, 5 + i * 15), n, fill=(255, 255, 255)); i += 1
    im.save(out)
for k in sys.argv[2].split(','): view(k, '%s/p7d_%s.png' % (sys.argv[1], k)); print(k)
