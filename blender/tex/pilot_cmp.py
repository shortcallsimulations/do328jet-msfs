# DO328JET texture plan, phase 1 (pilot set): photo vs model crops for the detail inventory.
# Inputs: the three photos, the _cr_pa_*.png renders from the same solved cameras (registered +0.115), and region boxes = world
# bounding boxes of named objects (regions.json from Blender).  Photos with radial distortion (k1) are undistorted first, so the
# render (pinhole) lines up.  Output: tex/pilot/<region>_<cam>.jpg = photo on top, model below, same crop.
import json, sys, os, numpy as np
from PIL import Image, ImageDraw, ImageFont
D = os.path.dirname(os.path.abspath(__file__)); OUTD = os.path.join(D, 'pilot'); os.makedirs(OUTD, exist_ok=True)
RND = sys.argv[1]                                   # folder with _cr_pa_*.png and regions.json
CAMS = {
    'front': dict(photo='../photosolve/gs3/gs_front.jpg', json='../photosolve/gs3/cam_front.json', k1=None),
    'uhq': dict(photo='../photosolve/uhq2/uhq_undist_half.jpg', json=None, k1=0.0),
    'flight': dict(photo='../photosolve/gs3/gs_flight.jpg', json='../photosolve/gs3/cam_flight.json', k1=None),
}
REG = json.load(open(os.path.join(RND, 'regions.json')))      # {'cams': {name: {R, C, f, W, H}}, 'regions': {name: [[x,y,z]...]}}
def undistort(img, k1):
    if not k1: return img
    a = np.asarray(img).astype(np.float32); H, W = a.shape[:2]; cx, cy = W/2, H/2
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); ux, uy = xx-cx, yy-cy; s = 1+k1*(ux*ux+uy*uy)
    sx, sy = cx+ux*s, cy+uy*s
    x0 = np.clip(np.floor(sx).astype(int), 0, W-2); y0 = np.clip(np.floor(sy).astype(int), 0, H-2); fx = (sx-x0)[..., None]; fy = (sy-y0)[..., None]
    o = (a[y0, x0]*(1-fx)*(1-fy)+a[y0, x0+1]*fx*(1-fy)+a[y0+1, x0]*(1-fx)*fy+a[y0+1, x0+1]*fx*fy)
    return Image.fromarray(np.clip(o, 0, 255).astype(np.uint8))
def proj(c, P):
    R = np.array(c['R']); C = np.array(c['C']); q = (R @ (np.array(P)-C).T).T
    ok = q[:, 2] > 0.05; u = c['f']*q[:, :2]/q[:, 2:3]+np.array([c['W']/2, c['H']/2]); return u, ok
try: FONT = ImageFont.truetype('DejaVuSans.ttf', 26)
except Exception: FONT = ImageFont.load_default()
done = []
for cam, spec in CAMS.items():
    c = REG['cams'].get(cam)
    if c is None: continue
    k1 = spec['k1'] if spec['k1'] is not None else json.load(open(os.path.join(D, spec['json']))).get('k1', 0.0)
    ph = undistort(Image.open(os.path.join(D, spec['photo'])).convert('RGB'), k1)
    rd = Image.open(os.path.join(RND, '_cr_pa_%s.png' % cam)).convert('RGB')
    assert ph.size == rd.size, (cam, ph.size, rd.size)
    W, H = ph.size
    for rn, pts in REG['regions'].items():
        u, ok = proj(c, pts)
        if ok.sum() < len(pts): continue
        x0, y0 = u.min(0); x1, y1 = u.max(0); pw, ph_ = (x1-x0)*0.12+12, (y1-y0)*0.12+12
        x0, y0, x1, y1 = int(max(0, x0-pw)), int(max(0, y0-ph_)), int(min(W, x1+pw)), int(min(H, y1+ph_))
        if x1-x0 < 60 or y1-y0 < 40 or (x1-x0)*(y1-y0) < 0.25*(u.max(0)-u.min(0)).prod(): continue
        a, b = ph.crop((x0, y0, x1, y1)), rd.crop((x0, y0, x1, y1))
        sc = min(1600/a.width, 900/a.height, 3.0)
        a = a.resize((int(a.width*sc), int(a.height*sc)), Image.LANCZOS); b = b.resize(a.size, Image.LANCZOS)
        out = Image.new('RGB', (a.width, a.height*2+8), (255, 255, 255)); out.paste(a, (0, 0)); out.paste(b, (0, a.height+8))
        d = ImageDraw.Draw(out)
        for y, t in ((6, 'photo (%s)' % cam), (a.height+14, 'model')):
            d.rectangle((6, y, 6+len(t)*15, y+32), fill=(0, 0, 0)); d.text((12, y+2), t, fill=(255, 255, 0), font=FONT)
        fn = os.path.join(OUTD, '%s_%s.jpg' % (rn, cam)); out.save(fn, quality=90); done.append((rn, cam, (x0, y0, x1, y1)))
json.dump(done, open(os.path.join(OUTD, 'index.json'), 'w'), indent=1)
print(len(done), 'crops'); [print(d) for d in done]
