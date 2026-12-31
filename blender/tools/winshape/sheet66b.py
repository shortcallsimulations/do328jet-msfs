import textwrap
from PIL import Image, ImageDraw, ImageFont
exec(open('sheet66.py').read().split('OUT = ')[0])          # fonts + helpers (lab, fitw, grid, sheet)
OUT = '/tmp/claude-0/-home-claude/9a9a11ca-cdee-517c-b2bc-673d66746a0b/scratchpad/winshape/'
R = '/mnt/user-data/uploads/do328jet/blender/tex/v066b/'
da = Image.open(OUT+'da2b_undist.jpg').convert('RGB'); a = Image.open(R+'ext_da2_before.png').convert('RGB'); b = Image.open(R+'ext_da2_after.png').convert('RGB')
box = (900, 170, 1250, 375)
c0, c1, c2 = [im.crop(box).resize((760, 445), Image.LANCZOS) for im in (da, a, b)]
r1 = [lab(c0.copy(), 'DenverAir photo'), lab(Image.blend(c0, c1, 0.5), 'Photo + model BEFORE (round, bulging sill)'), lab(Image.blend(c0, c2, 0.5), 'Photo + model AFTER (flatter)')]
def pair(n, t0, t1, crop=None):
    A = Image.open(R+n+'_before.png').convert('RGB'); B = Image.open(R+n+'_after.png').convert('RGB')
    if crop: A, B = A.crop(crop), B.crop(crop)
    return [lab(fitw(A, 896), t0), lab(fitw(B, 896), t1)]
r2 = pair('ext_graze', 'Before - looking aft along the side', 'After')
r3 = pair('ext_quarter', 'Before - front quarter', 'After')
r4 = pair('int_sidewin', 'Before - inside, captain side window', 'After (EFB rides on the glass)')
txt = [
 'Applied in Blender (NOT saved - the file on disk is still v0.66): the nose surface is re-faired round the side window only (STA 3.46-4.43, WL 2.47-3.32, both sides); nothing else on the nose moved (windshield, A-post, roof, radome, probes identical).  Sill on the photo line within 3-11 mm, panel curve 33-38 mm -> 18-24 mm deep.',
 'Moved with the skin: side glass, retainers + screws, document-hatch plate, side-wall lining and everything on it (side panels, CB panels, cup holders, alcove, console light + knob, mic holders) - the cockpit is up to 3.4 cm narrower at the sill, like the skin.',
 'EFB: suction cups re-seated on the flatter glass (mount tilts 4.8 deg); the tablet keeps its angle and comes 2.8 cm towards you.',
 'Checks: nothing pokes out of the skin, lining 33 mm clear of the inner skin, document door swing clear (tiller 33 mm at 56 deg), quad nose rebuilt (closed, still parked).',
 'Say the word and I save, export and deploy it (Exterior + Interior).']
sheet('Flatter side window applied - before / after vs the DenverAir photo (reference only, not packaged)', grid([r1, r2, r3, r4], 1800), txt, OUT+'v066_window_flatter_applied.jpg')
