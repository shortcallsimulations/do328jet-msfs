# r13 review sheet (outputs only: contains reference-photo crops)
import sys; sys.path.insert(0, '/home/claude/do328/pm/sheets'); sys.path.insert(0, '/home/claude/do328/pm')
from sh import *
from PIL import Image, ImageDraw
import warpW
R = '/tmp/claude-0/pm/'; S = '/mnt/user-data/uploads/do328jet/blender/review/pm/'
AFT = sys.argv[1] if len(sys.argv) > 1 else 'b12'
warpW.S = S+AFT+'/'
box = (600, 0, 3300, 1300)
P = warpW.photo(box); B = Image.open(R+'w6_top_rend.jpg').crop((300, 0, 1650, 650)); A = warpW.warp(box)
def lab3(ims, tags):
    out = []
    for im, t in zip(ims, tags):
        im, _ = fit(im); tag(im, t, 'bl' if t.startswith('AFTER') or t.startswith('BEFORE') else 'tl'); out.append(im)
    return out
P1, B1, A1 = lab3([P, B, A], ['PHOTO', 'BEFORE (v1.00)', 'AFTER (r13)'])
s = P1.width/P.width
for im in (P1, B1, A1):
    callout(im, 1, (int((1250-600)*0.5*s), int(110*0.5*s*2/2)))     # rail
    callout(im, 2, (int((2690-600)*0.5*s), int(640*0.5*s)))        # post top
# A-post / side window (wL), photo | before | after
box2 = (0, 300, 1120, 1700)
P2 = warpW.photo(box2); A2 = warpW.warp(box2)
B2 = Image.open(R+'w6_wL_rend.jpg').crop((0, 150, 560, 850))
edge = {450: 115, 525: 150, 600: 185, 675: 221, 750: 256, 825: 292, 900: 328, 975: 363, 1050: 397, 1125: 433, 1200: 468, 1275: 503, 1350: 539, 1425: 574}
pe = [((x-box2[0])*0.5, (y-box2[1])*0.5) for y, x in sorted(edge.items())]
row = []
for im, t in ((P2, 'PHOTO'), (B2, 'BEFORE'), (A2, 'AFTER')):
    im = im.copy(); d = ImageDraw.Draw(im); d.line(pe, fill=GRN, width=4)
    im = im.resize((356, int(356*im.height/im.width)), Image.LANCZOS); tag(im, t, 'bl'); callout(im, 3, (300, 40)); row.append(im)
rowA = Image.new('RGB', (W, row[0].height), BG)
for i, im in enumerate(row): rowA.paste(im, (i*362, 0))
# pilot-eye / jump-seat views before | after
def pair(name, ttl, crop=None):
    a = Image.open(S+'b8/'+name+'_full_ev.png').convert('RGB') if name not in ('swFoot',) else Image.open(S+'b11/'+name+'_full_ev.png').convert('RGB')
    b = Image.open(S+AFT+'/'+name+'_full_ev.png').convert('RGB')
    if crop: a = a.crop(crop); b = b.crop(crop)
    a = a.resize((536, int(536*a.height/a.width)), Image.LANCZOS); b = b.resize(a.size, Image.LANCZOS)
    tag(a, 'BEFORE', 'bl'); tag(b, 'AFTER', 'bl')
    r = Image.new('RGB', (W, a.height+44), BG); d = ImageDraw.Draw(r); d.text((16, 6), ttl, font=font(28), fill=YEL)
    r.paste(a, (0, 44)); r.paste(b, (544, 44)); return r
rows = [pair('railL', 'Captain\'s seat, looking up-left at the rail'), pair('postTop', 'Captain\'s seat, centre post top', (180, 60, 1220, 760)),
        pair('swEdge', 'Jump seat, LH A-post and side window'), pair('swFoot', 'A-post foot at the sill', (250, 0, 1400, 1000))]
C1 = Image.open(R+'hqif_left.jpg').convert('RGB'); C2 = Image.open(S+'b5/ceilL2_full_ev.png').convert('RGB'); C3 = Image.open(S+AFT+'/ceilL2_full_ev.png').convert('RGB')
c1 = C1.resize((356, int(356*C1.height/C1.width)), Image.LANCZOS); c2 = C2.crop((0, 100, 1400, 1000)).resize((356, 229), Image.LANCZOS); c3 = C3.crop((0, 100, 1400, 1000)).resize((356, 229), Image.LANCZOS)
tag(c2, 'BEFORE', 'bl'); tag(c3, 'AFTER', 'bl')
c1 = c1.crop((0, 0, 356, 229)); tag(c1, 'PHOTO', 'bl')
rowC = Image.new('RGB', (W, 229), BG); rowC.paste(c1, (0, 0)); rowC.paste(c2, (362, 0)); rowC.paste(c3, (724, 0))
L = [(1, 'Visor rail rebuilt on a new path: raised about 1 cm at the A-post end and about 4 cm at the inboard end, and shortened by 24 cm so it stops short of the overhead console like the photo. Same 18 x 10 mm channel section. The light header strip now shows under it.', RED),
     (2, 'Windshield head near the centre post: the frame lip and the centre-post flare are squeezed up toward the glass edge, and the windshield seal is raised up to 2.5 cm in the top-inboard corner. The photo shows glass right up to the overhead console lip there. Visible glass now matches the photo to within about 2 mm across the inboard half; next to the post a small fillet remains (about 1.5 cm).', RED),
     (3, 'Side-window forward edge moved forward along the glass: nothing at the window head, about 1 cm a third of the way down, about 3 cm from mid-height to the sill. The seal, frame, A-post aft face, the sill with its vents and the lining behind the post all move together. The post is narrower on the window side; its windshield side is unchanged. From the solved camera the post edge now lands within about half a centimetre of the photo edge (green line).', RED),
     (None, 'Both sides are mirrored. Glass, exterior skin and the windshield-side edge of the A-post are untouched. Nothing is in the main file yet; it is in a separate copy until you OK it.', YEL),
     (None, 'Known compromises: a small faceted fillet remains where the post meets the overhead console (cleaner geometry won over the last 1.5 cm). The side-window edge relies on the photo at the very edge of the frame; if your close-up photo shows otherwise I can dial it back.', YEL)]
parts = [header('Review r13: audit items 1-3', 'Items 1-3 from the audit, built in a copy of the main file. Same solved camera as the audit: photo / before / after.'), P1, B1, A1, rowA]+rows+[rowC, textblock(L, title='What changed')]
out = stack(parts); out.save('/mnt/user-data/outputs/pm_audit/4_r13_review.jpg', quality=86); print(out.size)
