# r17 flat-ceiling review sheet (outputs only - photo crops: never commit / package / publish)
import sys; sys.path.insert(0, '/home/claude/do328/pm/sheets')
from sh import *
from PIL import Image, ImageEnhance
U = '/mnt/user-data/uploads/do328jet/blender/review/pm/'; PD = '/tmp/claude-0/pads/'
def im(p): return Image.open(p).convert('RGB')
def pair(a, b, ta, tb, h=None):
    w = (W - 8) // 2
    a2 = a.resize((w, int(a.height * w / a.width)), Image.LANCZOS); b2 = b.resize((w, int(b.height * w / b.width)), Image.LANCZOS)
    hh = max(a2.height, b2.height); o = Image.new('RGB', (W, hh), BG); o.paste(tag(a2, ta), (0, 0)); o.paste(tag(b2, tb), (w + 8, 0)); return o
def row(x, t): x, _ = fit(x); return tag(x, t)
p3 = im(PD + 'p3c.jpg')
r1 = row(p3, 'YOUR PHOTO 3 (flat style)'); callout(r1, 1, (420, 300)); callout(r1, 2, (760, 330))
bef = im(U + 'r17_survey/p3L_pad_full_ev.png').crop((300, 0, 1600, 760)); aft = im(U + 'r17/p3L_full_ev.png').crop((300, 0, 1600, 760))
r2 = pair(bef, aft, 'NOW (v1.04)', 'NEW (r17)'); callout(r2, 1, (W // 2 + 180, 170)); callout(r2, 2, (W // 2 + 4 + 240, 230))
p9 = im(PD + 'p9_new.jpg'); u = im(U + 'r17/uhq_full_ev.png'); ub = im(U + 'r17_before/uhq_full_ev.png')
p9c = p9.crop((0, 0, p9.width, int(p9.height * 0.36))); uc = u.crop((0, 0, u.width, int(u.height * 0.26))); ubc = ub.crop((0, 0, ub.width, int(ub.height * 0.36)))
r3 = row(ImageEnhance.Brightness(p9c).enhance(1.15), 'YOUR NEW PHOTO (top)'); r4 = row(uc, 'MODEL r17, near the same view')
cb = im(U + 'r17_survey/conL_pad_full_ev.png').crop((0, 0, 1600, 1000)); ca = im(U + 'r17/conL_full_ev.png').crop((0, 0, 1600, 1000))
r5 = pair(cb, ca, 'NOW', 'NEW: looking up, LH'); callout(r5, 2, (W // 2 + 4 + 252, 100))
rb = im(U + 'r17_before/readL_full_ev.png'); ra = im(U + 'r17/readL_full_ev.png')
r6 = pair(rb.crop((250, 150, 1150, 800)), ra.crop((250, 150, 1150, 800)), 'NOW', 'NEW: reading light'); callout(r6, 3, (W // 2 + 4 + 330, 150))
T = [(1, 'The padded panel is gone. The ceiling between the console and the visor rail is now one smooth surface in the lining colour, with no rim and no seam.', GRN),
     (2, 'New dark round trim tube (28 mm) along both sides of the overhead console, where it meets the ceiling. It runs from the end of the visor rail at the windshield back to the console\'s aft end, as in photo 3.', GRN),
     (3, 'The reading lights sat on the pad. They are moved up 26 mm onto the new ceiling, at the same spot with the same aim, and the bulge is now lining colour. Their light positions in systems.cfg move with them.', GRN),
     (None, 'Unchanged: visors, visor rails, and the corner above the side window. Built in a copy, so nothing is swapped in or deployed yet. Is the tube about the right size and colour, and do you want it deployed?', YEL)]
out = stack([header('Roof: flat style (option B)', 'Built in a copy of v1.04. Your photo 3 against the model as it is now and after the change.'), r1, r2, r5, r6, textblock(T, title='What changed')])
out.save('/mnt/user-data/outputs/pm_audit/10_r17_flat_ceiling.jpg', quality=84); print(out.size)
