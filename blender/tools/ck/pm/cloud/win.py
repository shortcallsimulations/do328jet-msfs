import sys; sys.path.insert(0, '.')
from sh import *
from PIL import Image, ImageDraw
R = '/tmp/claude-0/pm/'
# --- row A: UHQ top, registered (wide render b6 warped into photo coords, scale 0.5)
P = Image.open(R + 'w6_top_photo.jpg'); M = Image.open(R + 'w6_top_rend.jpg')
P, s = fit(P); M, _ = fit(M)
cA = {1: ((277, 187), (270, 153)), 2: ((1440, 285), (1305, 345)), 3: ((675, 112), (750, 180)), 4: ((210, 375), (210, 375))}
for n, (pp, mp) in cA.items(): callout(P, n, (pp[0] * s, pp[1] * s)); callout(M, n, (mp[0] * s, mp[1] * s))
tag(P, 'PHOTO'); tag(M, 'MODEL, same camera', pos='bl')
# --- row B: UHQ LH A-post / side window (same warp)
edge = {450: 115, 525: 150, 600: 185, 675: 221, 750: 256, 825: 292, 900: 328, 975: 363, 1050: 397, 1125: 433, 1200: 468, 1275: 503, 1350: 539, 1425: 574}
first = {450: 20, 525: 40, 600: 60, 675: 80, 750: 80, 825: 100, 900: 120, 975: 120, 1050: 140, 1125: 140}
k = 0.5; box = (0, 150, 560, 850)
B1 = Image.open(R + 'w6_wL_photo.jpg').crop(box); B2 = Image.open(R + 'w6_wL_rend.jpg').crop(box)
def pl(pts): return [(x * k - box[0], y * k - box[1]) for x, y in pts]
pe = pl([(edge[y], y) for y in sorted(edge)]); me = pl([(edge[y] - first[y] + 10, y) for y in sorted(first)])
for im in (B1, B2):
    d = ImageDraw.Draw(im); d.line(pe, fill=GRN, width=4); d.line(me, fill=RED, width=4)
sB = 536 / B1.width
B1 = B1.resize((536, int(B1.height * sB)), Image.LANCZOS); B2 = B2.resize((536, int(B2.height * sB)), Image.LANCZOS)
tag(B1, 'PHOTO', pos='bl'); tag(B2, 'MODEL', pos='bl')
cy = int((1000 * k - box[1]) * sB); cx = int((330 * k - box[0]) * sB) - 70
callout(B1, 5, (cx, cy)); callout(B2, 5, (cx, cy))
rowB = Image.new('RGB', (W, B1.height), BG); rowB.paste(B1, (0, 0)); rowB.paste(B2, (544, 0))
L = [(1, 'Windshield outboard-top corner: model glass reaches ~2-5 cm higher than the photo; the real frame band is wider there (both sides).', RED),
     (2, 'Centre-post top flare: model flare is about twice as wide and cuts off the inboard-top corner of both windshields. Real post stays narrow up to a small radius under the overhead console.', RED),
     (3, 'Visor rail (also on the ceiling sheet): model rail sits on the windshield head and runs down to the console\'s bottom corner. Real rail is ~1 cm higher at the outboard end and ~4 cm higher inboard, with a light header strip under it, and stops at the side of the overhead console.', RED),
     (4, 'LH A-post: two compass-correction cards and a small round button near the top are missing (the RH post has a small round fitting too).', RED),
     (5, 'A-post vs side window (green = photo edge, red = model edge): seen from the aisle, the model post hides 0.5 cm of side-window glass at the top, growing to ~3.5 cm halfway down. The post\'s aft-inboard edge stands ~5 cm proud of the opening; the real lining runs straight into the window reveal. From the pilot\'s eye the gap is small, so this mostly shows from the jump seat and outside views.', RED),
     (None, 'Still open from before: the windshield edge along the A-post. This photo agrees within ~1 cm on the LH side; two other photos disagree by 2-4 cm, so I want one more straight-on photo before moving it.', YEL),
     (None, 'Matches: side-window top and sill lines, sill vent slots, glareshield line, windshield bottom edge, side-window seal width.', GRN)]
out = stack([header('Window frames', 'Ultra-high-quality photo; the model is rendered through the same solved camera, so shapes can be compared directly.'), P, M, rowB, textblock(L, title='What differs')])
out.save('/mnt/user-data/outputs/pm_audit/2_window_frames.jpg', quality=86); print(out.size)
