# r15 review sheets (outputs only - contain reference-photo crops: never commit / package / publish)
import sys; sys.path.insert(0, '/home/claude/do328/pm/sheets')
from sh import *
from PIL import Image
U = '/mnt/user-data/uploads/do328jet/blender/review/pm/'
B1 = U + 'r15_before/'; B2 = U + 'r15_before2/'; A = U + 'r15_after/'; P35 = U + 'r15_pose_f35/'; P100 = U + 'r15_pose_f100/'
REF = '/mnt/user-data/uploads/DO328 Jet/Cockpit/'
OUT = '/mnt/user-data/outputs/pm_audit/'
def im(p, box=None):
    x = Image.open(p).convert('RGB')
    return x.crop(box) if box else x
def pair(a, b, ta='BEFORE', tb='AFTER', h=None):
    w = (W - 8) // 2
    a = a.resize((w, int(a.height * w / a.width)), Image.LANCZOS); b = b.resize((w, int(b.height * w / b.width)), Image.LANCZOS)
    hh = max(a.height, b.height); row = Image.new('RGB', (W, hh), BG)
    tag(a, ta); tag(b, tb); row.paste(a, (0, 0)); row.paste(b, (w + 8, 0)); return row
def trio(ims, tags):
    w = (W - 16) // 3; ims = [x.resize((w, int(x.height * w / x.width)), Image.LANCZOS) for x in ims]
    hh = max(x.height for x in ims); row = Image.new('RGB', (W, hh), BG)
    for k, (x, t) in enumerate(zip(ims, tags)): tag(x, t); row.paste(x, (k * (w + 8), 0))
    return row
def band(text):
    x = Image.new('RGB', (W, 64), (40, 44, 52)); d = ImageDraw.Draw(x); d.text((20, 12), text, font=font(34), fill=YEL); return x

# ---------------------------------------------------------------- sheet A: pedestal (items 9, 10, 12, 13, 14, 11)
ph = Image.open('/tmp/claude-0/pm/rg/uhq_ped_photo.jpg').convert('RGB'); ub = Image.open('/tmp/claude-0/r15/uhq_ped_before.jpg'); ua = Image.open('/tmp/claude-0/r15/uhq_ped_after.jpg')
box = (520, 80, 1500, 1100)
top = trio([ph.crop(box), ub.crop(box), ua.crop(box)], ['PHOTO', 'v1.02', 'r15'])
partsA = [header('r15: pedestal items 9-14', 'Built in a copy, nothing swapped or deployed. Top: UHQ photo vs the model through its solved camera.'), top]
partsA += [band('9  LDG EMG handle: flush in a pocket'), pair(im(B1 + 'ldg_full_ev.png'), im(A + 'ldg_full_ev.png')),
           trio([im(A + 'ldg_full_ev.png', (200, 200, 1200, 800)), im(P35 + 'ldg_full_ev.png', (200, 200, 1200, 800)), im(P100 + 'ldg_full_ev.png', (200, 200, 1200, 800))], ['STOWED', 'LIFTED', 'PULLED']),
           band('10  Park brake: flat paddle'), pair(im(B1 + 'pbrake_full_ev.png'), im(A + 'pbrake_full_ev.png')), pair(im(B2 + 'pbrakeR_full_ev.png'), im(A + 'pbrakeR_full_ev.png')),
           band('12 flap cap  13 TOGA  14 NWS HIGH'), pair(im(B1 + 'flap_full_ev.png'), im(A + 'flap_full_ev.png')), pair(im(B1 + 'toga_full_ev.png', (300, 300, 1200, 900)), im(A + 'toga_full_ev.png', (300, 300, 1200, 900))),
           pair(im(B1 + 'nws_full_ev.png', (350, 200, 1050, 750)), im(A + 'nws_full_ev.png', (350, 200, 1050, 750)))]
TA = [(9, 'LDG EMG: grey T-grip (68 x 20 mm) with red LDG / EMG lettering and slanted red stripes on top, stowed flush in a dark pocket cut into the hump at the forward end of its slot (colour handout). The pull now lifts the grip 19.5 mm straight out of the pocket, then swings it aft to the same pulled position as before. Clearance along the whole travel is at least 4 mm.', RED),
      (10, 'Park brake: the round tube is now a flat blade (20 x 14 mm, squared section), straight with the head flaring outboard to a flat slanted top, no cane hook. Stripes, plate and screws sit on the new faces.', RED),
      (12, 'Flap handle cap 28 % lower (25 to 18 mm) and light grey. The white markings keep their own material.', RED),
      (13, 'TOGA buttons: dark green instead of bright green.', RED),
      (14, 'NWS HIGH: key and bezel 1.3x with a black lens. The ON legend and the NWS HIGH label keep their size; the label moves 2.5 mm forward.', RED),
      (11, 'Quadrant cover colour: no change. The cover already uses the main-panel paint (same blue as the handout); the photo difference is lighting. A daylight sim screenshot would settle it.', GRN)]
partsA.append(textblock(TA, title='What changed'))
a = stack(partsA); a.save(OUT + '6a_r15_pedestal.jpg', quality=84); print('A', a.size)

# ---------------------------------------------------------------- sheet B: ceiling / post (items 5, 6, 7, 8)
rf = Image.open(REF + 'high quality in flight.jpg').convert('RGB'); s = rf.width / 1380
refc = rf.crop(tuple(int(v * s) for v in (0, 60, 360, 420)))
partsB = [header('r15: ceiling and A-post items 5-8', 'Same copy as sheet 6a. Reference: the in-flight cockpit photo (left side).'),
          pair(refc, im(A + 'ceilL_full_ev.png', (0, 280, 760, 1000)), 'PHOTO', 'r15'),
          band('5  Sun visor (static, deployed)'), pair(im(B2 + 'visorL_full_ev.png'), im(A + 'visorL_full_ev.png')),
          band('6  Reading light'), pair(im(B2 + 'readL_full_ev.png'), im(A + 'readL_full_ev.png')),
          band('7  A-post cards + button   8  ceiling seam'), pair(im(B1 + 'apostL_full_ev.png'), im(A + 'apostL_full_ev.png')), pair(im(B1 + 'ceilL_full_ev.png'), im(A + 'ceilL_full_ev.png')),
          pair(im(B1 + 'cockpitWide_full_ev.png'), im(A + 'cockpitWide_full_ev.png'))]
TB = [(5, 'Sun visors L / R: blue see-through panel (24 x 17 cm, 45 % tint) on a ribbed black pivot knob, short arm to a carriage on the visor rail. Static, deployed beside the pilot at the side window as in the photo (stowing it flat would hit the overhead console or the reading light). Clickable stow / deploy can follow.', RED),
      (6, 'Reading lights L / R: moved to the outboard ceiling edge just aft of the A-post top, as a soft headliner bulge with a ribbed black spot aimed at the lap. Names, click spot and the ON/OFF DIM knob clip are kept (the spot itself is the knob). The light source (lightdef 18 / 19) moves with it at deploy.', RED),
      (7, 'LH A-post: two generic compass-correction cards (no registration) and a small round button above them; RH post: a small round fitting.', RED),
      (8, 'Ceiling pad seam: soft grey a little darker than the headliner instead of near-black, so the ceiling reads as one smooth panel.', RED)]
partsB.append(textblock(TB, title='What changed'))
b = stack(partsB); b.save(OUT + '6b_r15_ceiling.jpg', quality=84); print('B', b.size)
