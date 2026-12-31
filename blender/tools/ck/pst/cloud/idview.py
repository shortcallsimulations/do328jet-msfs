# object-id colour views of the dump (cloud rasteriser) for geometry inspection
import numpy as np, json, math, sys
sys.path.insert(0, '/home/claude/do328/ns'); sys.path.insert(0, '/home/claude/do328/photosolve/sw'); sys.path.insert(0, '/home/claude/do328/pst')
import geo, rast
from rays import T, OID, NAMES
from PIL import Image, ImageDraw
def look_cam(C, Tg, fov, W, H):
    C = np.array(C, float); F = np.array(Tg, float) - C; F /= np.linalg.norm(F)
    yaw = math.atan2(F[0], F[1]); pitch = math.asin(F[2]); f = W / 2 / math.tan(math.radians(fov) / 2)
    return geo.Cam([*C, yaw, pitch, 0.0, f, 0, 0, 0], W, H)
EXCL = ('CKPT_EFB', 'INT_Env', 'CKPT_Seat', 'CKPT_HandMic', 'CKPT_MicCord', 'FUS_WinScrews')
PAL = [(230, 25, 75), (60, 180, 75), (255, 225, 25), (0, 130, 200), (245, 130, 48), (145, 30, 180), (70, 240, 240), (240, 50, 230), (210, 245, 60),
       (250, 190, 212), (0, 128, 128), (220, 190, 255), (170, 110, 40), (255, 250, 200), (128, 0, 0), (170, 255, 195), (128, 128, 0), (255, 215, 180), (0, 0, 128), (128, 128, 128)]
def idview(C, Tg, fov, out, W=1400, H=1000, side=1, extra=None, hide=()):
    c = look_cam(C, Tg, fov, W, H)
    tris = T; oid = OID; names = list(NAMES)
    if extra is not None:
        for nm, tr in extra: names.append(nm); tris = np.concatenate([tris, tr]); oid = np.concatenate([oid, np.full(len(tr), len(names) - 1)])
    keep = np.array([not names[o].startswith(EXCL) and not names[o].startswith(tuple(hide)) for o in oid]) & ((tris.mean(1)[:, 0] * side) > 0)
    used = sorted(set(oid[keep])); cmap = {o: i for i, o in enumerate(used)}
    cols = np.zeros((len(tris), 3)); 
    for o in used: cols[oid == o] = np.array(PAL[cmap[o] % len(PAL)]) / 255.0
    r = rast.render(c, tris, cols, oid, keep, supersample=1)
    E = rast.edges(r, crease_deg=40)
    img = (r['rgb'] * 255).astype(np.uint8); img[E] = (img[E] * 0.35).astype(np.uint8)
    im = Image.fromarray(img); d = ImageDraw.Draw(im)
    vis = [o for o in used if (r['oid'] == o).sum() > 300]
    for i, o in enumerate(vis):
        d.rectangle([5, 5 + i * 16, 18, 17 + i * 16], fill=PAL[cmap[o] % len(PAL)]); d.text((22, 5 + i * 16), names[o], fill=(255, 255, 255))
    im.save(out); return r
if __name__ == '__main__':
    pass
