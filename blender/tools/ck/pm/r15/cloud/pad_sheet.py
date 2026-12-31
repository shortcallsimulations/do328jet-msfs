# roof-pad check sheet (outputs only - photo crops)
import sys; sys.path.insert(0, '/home/claude/do328/pm/sheets')
from sh import *
from PIL import Image, ImageEnhance
P = '/mnt/user-data/uploads/DO328 Jet/Cockpit/'; U = '/mnt/user-data/uploads/do328jet/blender/review/pm/r15_pad/'
ph = Image.open(P + 'high quality in flight.jpg').convert('RGB')
L = ImageEnhance.Contrast(ph.crop((0, 0, 1100, 420))).enhance(1.6); Rr = ImageEnhance.Contrast(ph.crop((1100, 0, 2064, 420))).enhance(1.6)
mL = Image.open(U + 'ifL_full_ev.png').convert('RGB').crop((440, 60, 1600, 560)); mR = Image.open(U + 'ifR_full_ev.png').convert('RGB').crop((0, 60, 1220, 560))
hq = Image.open(P + 'highest quality but missing parts.jpg').convert('RGB'); hq = ImageEnhance.Brightness(ImageEnhance.Contrast(hq.crop((0, 0, int(hq.width * 0.5), int(hq.height * 0.28)))).enhance(1.4)).enhance(2.2)
def row(im, t):
    im, s = fit(im); tag(im, t); return im
a = row(L, 'PHOTO in flight, LH ceiling'); callout(a, 1, (150, 120)); callout(a, 2, (560, 140)); callout(a, 3, (930, 180))
b = row(mL, 'MODEL v1.03, similar view'); callout(b, 1, (186, 349)); callout(b, 2, (149, 177)); callout(b, 3, (392, 262))
c = row(Rr, 'PHOTO in flight, RH ceiling'); d = row(mR, 'MODEL v1.03, RH'); e = row(hq, 'PHOTO, another 328JET (LH ceiling)')
T = [(1, 'Outboard, above the side window: in the photos this is the PROUD part - a thick lining piece ending in a big rounded corner just aft of the A-post top, with the reading light hanging under that corner. In our model this area is flat liner and the reading light has its own small bulge.', RED),
     (2, 'Between the console and the visor rail: in the photos a flat, flush panel with no rim. Ours is a raised pillow pad (about 1.5-2 cm proud) with a rounded rim along the rail and the console.', RED),
     (3, 'Console side: the photos show a dark rounded trim strip down the console edge. Ours has no trim strip; the pad rim runs beside the blue console side.', RED),
     (None, 'The plan outline (where the two areas meet) is about right: the boundary runs through the reading light in both. What differs is which side is raised. These photos have no solved camera for the ceiling, so this is a look-alike comparison (positions to a few cm).', GRN)]
out = stack([header('Roof pads: photo vs model', 'In-flight photo (left and right ceiling) and a second 328JET, against v1.03 rendered from a similar spot.'), a, b, c, d, e, textblock(T, title='What differs')])
out.save('/mnt/user-data/outputs/pm_audit/7_roofpad_check.jpg', quality=84); print(out.size)
