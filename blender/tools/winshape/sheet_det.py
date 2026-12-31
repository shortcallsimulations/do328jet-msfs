import sys, json, numpy as np, cv2, textwrap
sys.path.insert(0, '/home/claude/do328')
import cockpit_geom as g
from PIL import Image, ImageDraw, ImageFont
F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 22); FS = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 18); FB = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 17)
W, H = 1600, 1106
p = np.array(json.load(open('cam_side_A.json'))['p']); rv, tv, f = p[:3], p[3:6], p[6]; K = np.array([[f, 0, W/2], [0, f, H/2], [0, 0, 1.]])
def proj(X):
    pr, _ = cv2.projectPoints(np.asarray(X, float), rv, tv, K, None); return pr.reshape(-1, 2)
ph = cv2.imread('/root/.claude/uploads/9a9a11ca-cdee-517c-b2bc-673d66746a0b/09faeb0e-image.jpg')
rn = cv2.imread('/mnt/user-data/uploads/do328jet/blender/tex/fusquad/nose_v22/pSideA_now_ctx.png')
x0, y0, x1, y1, sc = 300, 440, 760, 720, 2.6
def up(img): return cv2.resize(img[y0:y1, x0:x1], None, fx=sc, fy=sc, interpolation=cv2.INTER_CUBIC)
A = up(ph); B = up(rn); C = cv2.addWeighted(A, 0.5, B, 0.5, 0)
feats = [('Doc hatch', (480, 510), (3.6279, 2.5512), '+31 mm aft, +78 mm up'), ('Ext power', (545.5, 665.5), (4.0339, 1.8942), '-49 mm, +40 mm up'),
         ('AOA', (420, 535), (3.446, 2.486), '-51 mm, +28 mm'), ('Stby pitot?', (410.5, 593), (3.40, 2.18), '-54 mm, +77 mm'), ('Pitot?', (357.5, 676), (3.19, 1.81), '-47 mm, +73 mm')]
for nm, q, (ms, mw), txt in feats:
    mp = proj([(g.skin_x(ms, mw) if mw > 2.3 else g.skin_x(ms, mw), ms, mw)])[0]
    qa = (int((q[0]-x0)*sc), int((q[1]-y0)*sc)); ma = (int((mp[0]-x0)*sc), int((mp[1]-y0)*sc))
    for im_ in (C,):
        cv2.circle(im_, qa, 9, (0, 200, 0), 3, cv2.LINE_AA); cv2.circle(im_, ma, 9, (0, 0, 255), 3, cv2.LINE_AA); cv2.arrowedLine(im_, ma, qa, (0, 140, 255), 2, cv2.LINE_AA, tipLength=0.25)
        cv2.putText(im_, nm, (qa[0]+14, qa[1]-12), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (0, 0, 0), 4, cv2.LINE_AA); cv2.putText(im_, nm, (qa[0]+14, qa[1]-12), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (255, 255, 255), 2, cv2.LINE_AA)
def pil(a, t):
    im = Image.fromarray(cv2.cvtColor(a, cv2.COLOR_BGR2RGB)); d = ImageDraw.Draw(im); b = d.textbbox((0, 0), t, font=FB); d.rectangle((0, 0, b[2]+14, b[3]+10), fill=(0, 0, 0)); d.text((7, 4), t, fill=(255, 210, 40), font=FB); return im
ims = [pil(A, 'Your photo'), pil(B, "Today's model, same camera"), pil(C, '50/50 - red = model position, green = photo')]
w = ims[0].width
txt0 = ['Measured on the skin from the same solved camera (the one that puts the windows within ~1 cm):',
        'Document hatch: photo centre STA 3.659 / WL 2.629, dia 0.175 m - ours STA 3.628 / WL 2.551 (0.18). 31 mm further aft and 78 mm higher. Local check that does not depend on the camera: in the photo the hatch top is ~13 cm under the side-window opening, ours ~21 cm.',
        'External power door: ~5 cm further forward and ~4 cm higher. Probe holes (AOA, the two pitot mounting slots): ~5 cm forward and 3-8 cm higher than our probes.',
        'Caution: this museum airframe may be a turboprop 328 - the nose is shared, but probe fits could differ; the hatch and the power door are the same items on both.',
        'Nothing changed. Moving the document hatch also moves the cockpit alcove / door / latch built round it (v0.59); the power door and probes are exterior-only.']
txt = []
for t in txt0: txt += textwrap.wrap(t, 120, subsequent_indent='   ')
S = Image.new('RGB', (w, 50+3*ims[0].height+16+30*len(txt)+20), 'white'); d = ImageDraw.Draw(S)
d.rectangle((0, 0, w, 44), fill=(20, 20, 24)); d.text((10, 10), 'Nose details vs your side photo (reference only) - document hatch, power door, probes', fill='white', font=F)
y = 50
for im in ims: S.paste(im, (0, y)); y += im.height+8
for t in txt: d.text((12, y), t, fill=(20, 20, 20), font=FS); y += 30
S.save('v065_nose_details_vs_photo.jpg', quality=88); print(S.size)
