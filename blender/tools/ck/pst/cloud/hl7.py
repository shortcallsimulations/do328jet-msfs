# highlight views: chosen objects in strong colours, everything else grey (cloud rasteriser on the r7c dump)
import numpy as np, json, sys
sys.path.insert(0, '/home/claude/do328/ns'); sys.path.insert(0, '/home/claude/do328/photosolve/sw'); sys.path.insert(0, '/home/claude/do328/pst')
import idview, rast
from PIL import Image, ImageDraw
DUMP = sys.argv[3] if len(sys.argv) > 3 else '/mnt/user-data/uploads/do328jet/blender/review/pst_r7c/dump_r7c'
Z = np.load(DUMP + '.npz'); J = json.load(open(DUMP + '.json'))
T = Z['tris'].astype(float); OID = Z['oid']; NAMES = J['objects']
V = json.load(open('/home/claude/do328/photosolve/post/pst_views3.json'))
HL = {'CKPT_WinSill_L': (200, 200, 200), 'CKPT_WFSideWin_L': (255, 40, 40), 'CKPT_WFSideWinSeal_L': (255, 160, 0), 'CKPT_SidePanel_L': (40, 120, 255),
      'CKPT_GSCloseout_L': (0, 220, 120), 'CKPT_Liner': (200, 0, 200), 'CKPT_PanelWing_L': (255, 255, 0), 'CKPT_WinSillDeco_L': (0, 0, 0),
      'CKPT_APost_L': (150, 150, 110), 'CKPT_StowDoor_L': (0, 200, 220), 'CKPT_WingLower_L': (120, 60, 0), 'CKPT_WSFrame_L': (60, 0, 120), 'GLASS_Cockpit': (170, 230, 170)}
def view(k, out, W=800, H=550):
    C, Tg, fov = V[k]['look']; c = idview.look_cam(C, Tg, fov, W, H)
    keep = np.array([not NAMES[o].startswith(idview.EXCL) for o in OID]) & (T.mean(1)[:, 0] > 0)
    cols = np.full((len(T), 3), 0.45)
    for n, col in HL.items():
        if n in NAMES: cols[OID == NAMES.index(n)] = np.array(col) / 255
    r = rast.render(c, T, cols, OID, keep, supersample=1); E = rast.edges(r, crease_deg=40)
    img = (r['rgb'] * 255).astype(np.uint8); img[E] = (img[E] * 0.5).astype(np.uint8)
    im = Image.fromarray(img); d = ImageDraw.Draw(im); i = 0
    for n, col in HL.items():
        if n in NAMES and (r['oid'] == NAMES.index(n)).sum() > 50:
            d.rectangle([5, 5 + i * 15, 17, 16 + i * 15], fill=col, outline=(255, 255, 255)); d.text((22, 5 + i * 15), n, fill=(255, 255, 255)); i += 1
    im.save(out)
for k in sys.argv[2].split(','): view(k, '%s/hl_%s.png' % (sys.argv[1], k)); print(k)
