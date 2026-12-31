# review sheets for the v4 seats: sheet.py <v4dir> <v3dir> <out_prefix>
import sys, os
from PIL import Image, ImageDraw, ImageFont
V4, V3, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
FB = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 24); FS = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 19)
def im(d, n, w, h):
    p = os.path.join(d, n + '.png')
    if not os.path.exists(p): return Image.new('RGB', (w, h), (40, 40, 44))
    a = Image.open(p).convert('RGB'); r = max(w / a.width, h / a.height); a = a.resize((int(a.width * r), int(a.height * r)), Image.LANCZOS)
    x0 = (a.width - w) // 2; y0 = (a.height - h) // 2; return a.crop((x0, y0, x0 + w, y0 + h))
def sheet(rows, path, title, W=2400):
    H = sum(h + 40 for _, h in rows) + 60; S = Image.new('RGB', (W, H), (22, 22, 26)); d = ImageDraw.Draw(S)
    d.text((14, 14), title, fill=(255, 255, 255), font=FB); y = 60
    for cells, h in rows:
        x = 0; w = W // len(cells)
        for (src, name, label) in cells:
            S.paste(im(src, name, w - 6, h), (x + 3, y + 34)); d.text((x + 10, y + 6), label, fill=(240, 200, 120), font=FS); x += w
        y += h + 40
    S.save(path, quality=88); print(path, S.size)
sheet([([(V3, 'q_front', 'NOW (v3.1)'), (V4, 'q_front', 'PROPOSED v4 - from the front'), (V4, 'q_out', 'v4 - from the outboard side')], 600),
       ([(V3, 'q_back', 'NOW (v3.1) - rear'), (V4, 'q_back', 'v4 - rear: vinyl shell, life-vest pouch, reel housing, guide bar'), (V4, 'side_in', 'v4 - inboard side: hub, posts, controls')], 600),
       ([(V3, 'folded', 'NOW - armrests folded up'), (V4, 'folded', 'v4 - armrests folded up alongside the back (737 style)'), (V4, 'det_arm', 'v4 - armrest: vinyl pad + piping, riveted channel, hub')], 600)],
      OUT + '_1_overview.jpg', 'Crew seats v4 (proposed) vs now - EEVEE preview renders, captain seat (F/O mirrored); sheepskin unchanged')
sheet([([(V3, 'det_base', 'NOW - base'), (V4, 'det_base', 'v4 - base: track shoes + lock plunger, riveted covers, access plate, VERT lever, T fore/aft handle, reel lock'), ], 640),
       ([(V3, 'det_top', 'NOW - back top'), (V4, 'det_top', 'v4 - inertia reel + guide bar, straps over the top'), (V4, 'det_buck', 'v4 - 5-point harness: rotary buckle, adjusters, tongues')], 600)],
      OUT + '_2_details.jpg', 'Crew seats v4 - details (FCOM E&F p6 controls, D-CIRJ pano structure, harness photos)')
sheet([([(V3, 'ctx_door', 'NOW - from the cockpit door'), (V4, 'ctx_door', 'v4 - from the cockpit door (inboard armrests up)')], 700),
       ([(V3, 'ctx_pilot', 'NOW - captain eye'), (V4, 'ctx_pilot', 'v4 - captain eye (view to the pedestal unchanged)'), (V4, 'ctx_fo', 'v4 - from the F/O side')], 600)],
      OUT + '_3_context.jpg', 'Crew seats v4 - in the cockpit (roof hidden for light)')
sheet([([(V3, 'obs_stow', 'NOW - observer seat stowed'), (V4, 'obs_stow', 'v4 - stowed: painted back, equipment placards, release trigger, hinge (blue WARNING placard just above the frame)')], 700),
       ([(V3, 'obs_dep', 'NOW - observer seat deployed'), (V4, 'obs_dep', 'v4 - deployed: cushions, diagonal shoulder strap, lap belt + buckle, pin fittings')], 700)],
      OUT + '_4_jumpseat.jpg', 'Observer (jump) seat v4 - same hinges / animation (seat_observer), new detail')
