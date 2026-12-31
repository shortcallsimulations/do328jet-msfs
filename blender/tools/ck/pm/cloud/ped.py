import sys; sys.path.insert(0, '.')
from sh import *
from PIL import Image
R = '/tmp/claude-0/pm/'
box = (250, 120, 1500, 1080)
P = Image.open(R + 'rg/uhq_ped_photo.jpg').crop(box); M = Image.open(R + 'rg/uhq_ped_rend.jpg').crop(box)
P, s = fit(P); M, _ = fit(M)
pts = {1: ((640, 378), (640, 378)), 2: ((812, 208), (833, 208)), 3: ((826, 642), (847, 694)), 4: ((330, 820), (330, 820)), 5: (None, (225, 569)), 6: ((625, 625), (639, 636))}
for n, (pp, mp) in pts.items():
    if pp: callout(P, n, (pp[0] * s, pp[1] * s))
    if mp: callout(M, n, (mp[0] * s, mp[1] * s))
callout(M, 5, (479 * s, 569 * s))
tag(P, 'PHOTO (black-cover aircraft)'); tag(M, 'MODEL, same camera')
# colour reference row
C = Image.open(R + 'tq_cmp.jpg').crop((300, 560, 1160, 1090)); C = C.resize((536, int(536 * C.height / C.width)), Image.LANCZOS)
Mm = Image.open(R + 'rg/uhq_ped_rend.jpg').crop((480, 470, 1290, 1030)); Mm = Mm.resize((536, int(536 * Mm.height / Mm.width)), Image.LANCZOS)
h = max(C.height, Mm.height); row = Image.new('RGB', (W, h), BG); row.paste(C, (0, 0)); row.paste(Mm, (544, 0))
tag(C, 'PHOTO (blue cover)'); row.paste(C, (0, 0)); tag(Mm, 'MODEL'); row.paste(Mm, (544, 0))
callout(row, 4, (470, h - 40)); callout(row, 4, (544 + 470, h - 40))
L = [(1, 'LDG EMG lever (right of the power levers): on both reference aircraft it is a plain dark lever grip standing in its slot. The model lays a red-striped crossbar over it, under the DAU/ADC panel (close-up row).', RED),
     (2, 'Park-brake grip: real one is a flat paddle with a squared face; model is a round tube.', RED),
     (3, 'Flap handle cap: real cap is a wide, low light-grey block; model is a tall white cube.', RED),
     (4, 'Quadrant cover colour: model is a light, saturated blue; the blue-cover aircraft is a dark navy (lighting may account for part of this).', RED),
     (5, 'TOGA buttons on the lever knobs glow bright green; not visible on the photos.', RED),
     (6, 'NWS HIGH button: real lens is a larger dark square; model lens is small and grey.', RED),
     (None, 'Matches within a few pixels: pedestal outline, RMUs, CDU, lever slots and labels, spoiler guard, park-brake slot. The photo levers sit at CUT OFF, the model at IDLE (pose only, not a defect).', GRN)]
Z1 = Image.open(R + 'rg/uhq_ped_photo.jpg').crop((740, 370, 1100, 620)); Z2 = Image.open(R + 'rg/uhq_ped_rend.jpg').crop((740, 370, 1100, 620))
Z1 = Z1.resize((536, int(536 * Z1.height / Z1.width)), Image.LANCZOS); Z2 = Z2.resize((536, int(536 * Z2.height / Z2.width)), Image.LANCZOS)
zr = Image.new('RGB', (W, Z1.height), BG); tag(Z1, 'PHOTO close-up'); tag(Z2, 'MODEL'); zr.paste(Z1, (0, 0)); zr.paste(Z2, (544, 0))
callout(zr, 1, (int((835 - 740) * 536 / 360), int((540 - 370) * 536 / 360))); callout(zr, 1, (544 + int((960 - 740) * 536 / 360), int((470 - 370) * 536 / 360)))
out = stack([header('Pedestal / throttle quadrant', 'Ultra-high-quality photo with the model rendered through its solved camera, plus the blue-cover aircraft for colour.'), P, M, zr, row, textblock(L, title='What differs')])
out.save('/mnt/user-data/outputs/pm_audit/1_pedestal_tq.jpg', quality=86); print(out.size)
