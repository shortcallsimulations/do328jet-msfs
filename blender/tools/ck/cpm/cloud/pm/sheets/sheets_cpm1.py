# cabin photo-match round 1 sheets (outputs only: they contain reference-photo content)
import sys, textwrap
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, '.')
from pair import pair
FB = '/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf'; FR = '/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed.ttf'
OUT = '/mnt/user-data/outputs/pm_audit/'
import os; os.makedirs(OUT, exist_ok=True)
def caption(img, title, lines, w):
    f1 = ImageFont.truetype(FB, 24); f2 = ImageFont.truetype(FR, 20)
    w = max(w, img.width); txt = []
    for l in lines: txt += textwrap.wrap(l, int(w / 10.2)) or ['']
    h = 40 + 26 * len(txt) + 10
    c = Image.new('RGB', (w, img.height + h), (24, 25, 28)); c.paste(img, ((w - img.width) // 2, 0))
    d = ImageDraw.Draw(c); d.text((12, img.height + 8), title, font=f1, fill=(255, 220, 0))
    for i, l in enumerate(txt): d.text((12, img.height + 40 + 26 * i), l, font=f2, fill=(235, 235, 235))
    return c
def page(blocks, out, head):
    W = max(b.width for b in blocks); H = sum(b.height for b in blocks) + 60 + 8 * len(blocks)
    P = Image.new('RGB', (W, H), (12, 12, 14)); d = ImageDraw.Draw(P); d.text((12, 14), head, font=ImageFont.truetype(FB, 28), fill=(255, 255, 255))
    y = 60
    for b in blocks: P.paste(b, (0, y)); y += b.height + 8
    P.save(out, quality=86); print(out, P.size)
W = 2100
# ---- page A: aisle views
p49 = pair('p49_aft', 520); ov = Image.open('/tmp/claude-0/-home-claude/9a9a11ca-cdee-517c-b2bc-673d66746a0b/scratchpad/e49.jpg').convert('RGB')
ov = ov.resize((int(ov.width * 520 / ov.height), 520), Image.LANCZOS)
row = Image.new('RGB', (p49.width + ov.width + 6, 520), (20, 20, 22)); row.paste(p49, (0, 0)); row.paste(ov, (p49.width + 6, 0))
ImageDraw.Draw(row).text((p49.width + 12, 3), 'model edges (red) on photo 49', font=ImageFont.truetype(FB, 18), fill=(255, 220, 0))
A1 = caption(row, 'Aisle looking aft (Taos photo 49, camera solved from 11 window tops, 5 px rms; camera STA 7.40, eye WL 3.36)', ['Overlay: seat rows, seat-back outlines, window bezels, RH bin lower edge, LH overhead strip and the ceiling arcs all land on the photo - the cabin geometry matches.', 'Differences are in shape / finish: [1] seats, [2] carpet colour (photo dark navy, model light grey), [4] window bezels, [5] sidewall colour (Taos cream, model near-white).'], W)
A2 = caption(pair('p50_fwd', 520), 'Aisle looking forward (Taos photo 50; camera from the window tops, 15 px rms; our galley hidden for this view)', [
    'Its camera sits at about STA 13.7 - beside our galley - yet the photo shows double seats there: the aft layout of this aircraft differs from ours (the seat maps show 30-, 31- and 32-seat versions), so the rows do not line up aft. Not a model error. Same squawks [1] [2] [4] [5]; RH bins, ceiling and service-unit line match.'], W)
page([A1, A2], OUT + '28a_cabin_aisle.jpg', 'Cabin photo-match round 1 (model v1.13)  -  A: aisle views')
# ---- page B: seats, PSU, window
def two(a, b, h=520):
    pa, pb = pair(a, h), pair(b, h); r = Image.new('RGB', (pa.width + pb.width + 12, h), (12, 12, 14)); r.paste(pa, (0, 0)); r.paste(pb, (pa.width + 12, 0)); return r
B1 = caption(two('p40_seats', 'p27_seatback'), '[1] Seats (photos 40 side, 27 back)', [
    'Real: sculpted leather backrest with a headrest bulge and side bolsters, thick cushion with a rolled front edge, polished aluminium side frame sweeping from the leg up into the',
    'armrest, X-braced legs on the track; back: leather shell, light-grey tray with the latch at the top and the LIFE VEST / FASTEN SEAT BELT placard, fabric literature pocket.',
    'Model: flat backrest and cushion, tube frame with a diagonal strut, plain tray, no pocket. Size and row positions already match (page A overlay).'], W)
B2 = caption(two('p45_psu', 'p51_window'), '[3] Passenger service unit (photo 45)   [4] Window bezel (photo 51)', [
    '[3] Real, top to bottom: two large ribbed air vents in raised bulges; reading-light / orange attendant-call / reading-light buttons; frosted lens panel with the two reading lights and a',
    'red call light; black NO SMOKING / FASTEN SEAT BELT strip; blank oxygen door. Model: sign box on top, two round lights, small buttons, louvre grille - order and shapes differ.',
    '[4] Real: thick rounded-square frame (~6 cm) round an oval opening with a short smooth reveal. Model: boxy deep tunnel, squarer opening, shade housing visible.'], W)
page([B1, B2], OUT + '28b_cabin_seats_psu_window.jpg', 'Cabin photo-match round 1  -  B: seats, service unit, window')
# ---- page C: galley, lav, cockpit door, bins
C1 = caption(two('p20_galley', 'p35_lav'), '[6] Galley + service door (photo 20)   [7] Lavatory (photo 35)', [
    '[6] Real: two coffee makers with silver pots in the top compartments, black handset with a coiled cord, switch / lamp strip, red latches, white-grey standard units (no navy trolleys in',
    'view), black anti-slip plate at the door, EXIT sign over the door. Model: navy trolleys, plainer top section; layout and door position match.',
    '[7] Real (from the door): toilet in a flat-backed alcove, PUSH TO FLUSH placard with red arrow, NO SMOKING IN LAVATORY placard + ashtray on the side wall, roll holder. Model differs in',
    'arrangement - to check against photos 33 / 34 / 42 (rarely seen in the sim: low priority).'], W)
C2 = caption(two('p22_ckptdoor', 'p43_bins_open', 360), '[8] Forward partition (photo 22, older cabin)   [9] Bins open (photo 43, other operator)', [
    '[8] Broadly similar (door, EXIT sign, panels); needs a straight-on Taos-era photo before changing anything.',
    '[9] Bin shape and opening match; real adds a MAX LOAD placard inside each door and a vent louvre on the bin underside.'], W)
page([C1, C2], OUT + '28c_cabin_galley_lav_door_bins.jpg', 'Cabin photo-match round 1  -  C: galley, lavatory, forward partition, bins')
