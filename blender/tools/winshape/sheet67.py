from PIL import Image, ImageDraw, ImageFont
exec(open('sheet66.py').read().split('OUT = ')[0])
OUT = '/tmp/claude-0/-home-claude/9a9a11ca-cdee-517c-b2bc-673d66746a0b/scratchpad/winshape/'
R = '/mnt/user-data/uploads/do328jet/blender/tex/v067/'
da = Image.open(OUT+'da2b_undist.jpg').convert('RGB'); b0 = Image.open(R+'ext_da2_before.png').convert('RGB'); a2 = Image.open(R+'ext_da2_after2.png').convert('RGB')
box = (870, 460, 1090, 740)
c0, c1, c2 = [im.crop(box).resize((550, 700), Image.LANCZOS) for im in (da, b0, a2)]
r1 = [lab(c0.copy(), 'DenverAir photo'), lab(c1, 'Model before'), lab(c2, 'Model after'), lab(Image.blend(c0, c2, 0.5), 'Photo + after (50/50)')]
def pair(n0, n1, t0, t1, crop=None):
    A = Image.open(R+n0+'.png').convert('RGB'); B = Image.open(R+n1+'.png').convert('RGB')
    if crop: A, B = A.crop(crop), B.crop(crop)
    return [lab(fitw(A, 896), t0), lab(fitw(B, 896), t1)]
r2 = pair('ext_pitotL3_before', 'ext_pitotL3_after2', 'LH pitots - before', 'After')
r3 = pair('ext_pitotR_before', 'ext_pitotR_after2', 'RH pitot - before', 'After', (300, 150, 1400, 850))
r4 = pair('int_sidewin_shown2', 'int_sidewin_stowed2', 'EFB shown - click the suction cups...', '...it is stowed; click the same spot to bring it back')
txt = [
 'Pitot bases: each pitot (LH main, RH main, LH standby) now sits in a painted black ring on the skin, as on the DenverAir photo - outer 146 / inner 116 mm (measured on the photo through the solved camera: 144-148 / 114-119 mm; the Tempelhof 328-100 and SUN-AIR photos show the same ring as red or white quarter segments, ~150 mm).  The probes are bare stainless as on every photo (they were dark).  The ring is a 0.6 mm paint ribbon (same stand-off as the window retainers).',
 'EFB stow: click the suction cups -> the tablet and its mount disappear; click the same spot (an invisible box over the cups) -> they come back.  Both sides, independent (L:DO328_EFB_HIDE_L / _R), shown again on every flight load.  With it stowed the document hatch and its latch are in plain view from the seat.',
 'Built in Blender, NOT saved.  Model XML: only the 6 EFB components added (make_cfg reproduces the deployed XMLs exactly otherwise).  Say the word and I save, export and deploy (Exterior + Interior + Interior XML).']
sheet('v0.67: pitot bases (black rings, bare-metal probes) + EFB stow (reference photos for comparison only, not packaged)', grid([r1, r2, r3, r4], 1800), txt, OUT+'v067_pitots_efb_stow.jpg')
