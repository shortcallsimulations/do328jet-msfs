import json, textwrap, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 24); FS = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 19); FB = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 18)
R = '/mnt/user-data/uploads/do328jet/blender/tex/v066/'
def lab(img, t):
    d = ImageDraw.Draw(img); b = d.textbbox((0, 0), t, font=FB); d.rectangle((0, 0, b[2]+14, b[3]+10), fill=(0, 0, 0)); d.text((7, 4), t, fill=(255, 210, 40), font=FB); return img
def fitw(im, w): return im.resize((w, round(im.height*w/im.width)), Image.LANCZOS)
def grid(rows, Wd, gap=8):
    out = []
    for row in rows:
        n = len(row); w = (Wd-gap*(n-1))//n; ims = [fitw(im, w) for im in row]; h = max(i.height for i in ims)
        R_ = Image.new('RGB', (Wd, h), 'white')
        for k, im in enumerate(ims): R_.paste(im, (k*(w+gap), 0))
        out.append(R_)
    return out
def sheet(title, blocks, txt0, path, Wd=1800):
    txt = []
    for t in txt0: txt += textwrap.wrap(t, 168, subsequent_indent='   ') if t else ['']
    H = 50+sum(b.height+8 for b in blocks)+28*len(txt)+20
    S = Image.new('RGB', (Wd, H), 'white'); d = ImageDraw.Draw(S); d.rectangle((0, 0, Wd, 44), fill=(20, 20, 24)); d.text((10, 9), title, fill=(255, 255, 255), font=F)
    y = 50
    for b in blocks: S.paste(b, (0, y)); y += b.height+8
    for t in txt: d.text((12, y), t, fill=(20, 20, 20), font=FS); y += 28
    S.save(path, quality=88); print(path, S.size)
OUT = '/tmp/claude-0/-home-claude/9a9a11ca-cdee-517c-b2bc-673d66746a0b/scratchpad/winshape/'
# ---------------- sheet A: hatch / probes / TAT
da = Image.open(OUT+'da2b_undist.jpg').convert('RGB'); a = Image.open(R+'ext_da2_before.png').convert('RGB'); b = Image.open(R+'ext_da2_after.png').convert('RGB')
box = (560, 280, 1200, 760); c0, c1, c2 = [im.crop(box) for im in (da, a, b)]
rowA = [lab(c0.copy(), 'DenverAir photo'), lab(Image.blend(c0, c1, 0.5), 'Photo + model BEFORE (50/50)'), lab(Image.blend(c0, c2, 0.5), 'Photo + model AFTER (50/50)')]
sp = Image.open('/root/.claude/uploads/9a9a11ca-cdee-517c-b2bc-673d66746a0b/09faeb0e-image.jpg').convert('RGB'); a = Image.open(R+'ext_side_before.png').convert('RGB'); b = Image.open(R+'ext_side_after.png').convert('RGB')
box = (150, 380, 640, 740); s0, s1, s2 = [im.crop(box) for im in (sp, a, b)]
rowB = [lab(s0.copy(), 'Stripped-fuselage photo'), lab(Image.blend(s0, s1, 0.5), 'Photo + model BEFORE'), lab(Image.blend(s0, s2, 0.5), 'Photo + model AFTER')]
t0 = Image.open(R+'int_tmj_before.png').convert('RGB'); t1 = Image.open(R+'int_tmj_after.png').convert('RGB')
q0 = Image.open(R+'int_alcove_before.png').convert('RGB'); q1 = Image.open(R+'int_alcove_after.png').convert('RGB')
t0, t1, q0, q1 = [fitw(x, 896) for x in (t0, t1, q0, q1)]
rowC = [lab(t0, 'Cockpit, TMJ photo camera - BEFORE'), lab(t1, 'AFTER')]
rowD = [lab(q0, 'Hatch alcove close-up - BEFORE'), lab(q1, 'AFTER (console light + knob moved aft with it)')]
txtA = [
 'Hatch, probes and TAT moved to where the two solved photos put them (your OK: "You can go for it").  Not saved yet - the main .blend is untouched until you say so.',
 'Document hatch: centre STA 3.627 / WL 2.552 -> STA 3.665 / WL 2.630 (3.8 cm aft, 7.8 cm up).  Pitot main 5 cm fwd / 4 cm up, standby 4 cm fwd / 6 cm up, AOA vanes 4 cm fwd / 2 cm up, TAT 20 cm aft to just under the LH windshield sill.  Both photo overlays: AFTER sits on the photo (single outline), BEFORE shows doubled hatch / probes / TAT.',
 'Inside: alcove rebuilt round the new hatch (floor WL 2.473, arch top 2.719), lining cut cleanly; console light and its knob moved 13-11 cm aft so the door clears them.',
 'Door swing 0-58 deg: no contact; closest is the tiller at 45 mm (56 deg).  Hand mic 13 cm clear of the alcove.  Quad nose rebuilt for the new hatch (still parked, closed mesh).',
 'Note: from the captain design eye the hatch is behind the EFB tablet - it was before the move too (0% visible then, 4% now).  Lean / look down-left, or the EFB needs a stow position.',
 'Still to do after your OK: save, lightdef positions for the console lights in systems.cfg, export + deploy, ref.md + test card rows, git commit.']
sheet('v0.66 document hatch, probes, TAT - before / after vs the photos (reference only, not packaged)', grid([rowA, rowB, rowC, rowD], 1800), txtA, OUT+'v066_hatch_probes_check.jpg')
# ---------------- sheet B: side-window bulge
p = json.load(open(OUT+'cam_da2b.json'))['p']; rv, tv, f = np.array(p[:3]), np.array(p[3:6]), p[6]
K = np.array([[f, 0, 800], [0, f, 533.5], [0, 0, 1.]]); D = json.load(open(OUT+'prev_nose_v066N.json'))
ph = cv2.imread(OUT+'da2b_undist.jpg'); x0, y0, x1, y1 = 940, 180, 1220, 380; sc = 3.2
c = cv2.resize(ph[y0:y1, x0:x1], None, fx=sc, fy=sc, interpolation=cv2.INTER_CUBIC)
for nm, col in (('now', (0, 120, 255)), ('new', (255, 200, 0))):
    q, _ = cv2.projectPoints(np.array(D[nm]['lines'][0]), rv, tv, K, None); q = (q.reshape(-1, 2)-[x0, y0])*sc
    cv2.polylines(c, [np.round(q).astype(int).reshape(-1, 1, 2)], True, col, 2, cv2.LINE_AA)
ov = lab(Image.fromarray(cv2.cvtColor(c, cv2.COLOR_BGR2RGB)), 'DenverAir photo: orange = side window on today\'s nose, cyan = proposed')
B = R+'bulge/'
r1 = [ov]
plot = Image.open(OUT+'bulge_plot_N.png').convert('RGB')
r3 = [lab(fitw(Image.open(B+'frontL_now.png').convert('RGB').crop((250, 80, 1400, 1000)), 896), 'Today (front-left, smooth shading)'), lab(fitw(Image.open(B+'frontL_new.png').convert('RGB').crop((250, 80, 1400, 1000)), 896), 'Proposed')]
r4 = [lab(fitw(Image.open(B+'da2_now.png').convert('RGB').crop((150, 60, 1400, 900)), 896), 'Today, from the DenverAir camera'), lab(fitw(Image.open(B+'da2_new.png').convert('RGB').crop((150, 60, 1400, 900)), 896), 'Proposed')]
blocks = grid([r1], 1100)
b0 = Image.new('RGB', (1800, blocks[0].height), 'white'); b0.paste(blocks[0], (0, 0))
d = ImageDraw.Draw(b0); tx = ['Your question: yes - it does bulge more than the real one.', '', 'On the photo the lower edge of the side', 'window (sill) is much flatter than ours.', 'Ours bows outboard up to 4.5 cm more', 'over its forward half, and the panel', 'between sill and top edge is a round arc', '(3.3-3.8 cm sag) - that is the bulge', 'you circled.', '', 'Top edge and aft edge: within 1-2 cm', '(top reading less certain), corners', 'unchanged.']
for k, t in enumerate(tx): d.text((1120, 20+k*30), t, fill=(20, 20, 20), font=FS if k else FB)
blocks = [b0, fitw(plot, 1800)] + grid([r3, r4], 1800)
txtB = [
 'Proposal (NOT applied - your call): re-fair only the patch round the side window (STA 3.40-4.48, WL 2.3-3.4), both sides; everything outside it stays to 0.1 mm (windshield, A-post, roof, radome, probes).  Sill moves inboard to the photo line (within 3-11 mm of it, closest aft), panel sag 33-38 mm -> 18-24 mm, top edge within 5 mm of today, no concave spots.',
 'Knock-on if you say yes: rebuild FUS_Body skin + side-window glass, retainers, frame reveal and inner lining (scripted chain), the quad nose, and the hatch area moves ~9 mm inboard (doc door re-seated by its builder).  Then a fresh photo comparison before anything is saved.  Option B: leave the nose as is - the difference is subtle except at grazing angles.']
sheet('Side-window bulge: DenverAir photo vs today vs proposed flatter panel (reference only, not packaged)', blocks, txtB, OUT+'v066_window_bulge_proposal.jpg')
