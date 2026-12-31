# DO328JET - red warning panel (RWP) legend atlases (v0.36, 2026-10-09; the author: annunciator panel 'Both / blurry text').
# The v2.8 RWP lettering was mesh text (Arial Bold, cap 2.25 mm, strokes ~0.35 mm): about 4 px tall and half a pixel wide from the seat,
# so the sim's temporal anti-aliasing smeared it, and the dead-front lettering had almost no contrast on the smoked lens.  The legends
# are now textures (mipmapped, so they stay steady at any distance) on one quad per lens:
#   DO328_RWP_UNLIT_ALBD.PNG  smoked lens with grey dead-front lettering (albedo)
#   DO328_RWP_LIT_EMIS.PNG    lit state: bright red lettering over a dim red lens glow (emissive; the lit twin quads)
# Legends and cell sizes from mainpanel_geom.py (RWP, RWP_LEG = TMJ 31 Fig. 42).  Lettering: Liberation Sans Bold (SIL OFL 1.1; metric
# twin of the Arial Bold used for the mesh legends), cap 2.6 mm (half lenses) / 3.0 mm (full-height fire cells), fitted to the lens
# width less 1.2 mm a side.  Colours ESTIMATED.  Writes rwp_atlas.json: lens key -> UV rectangle (Blender convention, v up).
#   python3 gen_rwp.py <out dir>
import json, os, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter

PXMM = 20                                      # atlas texels per mm (the lens is ~0.55 mm per screen pixel from the seat)
SS = 4                                         # supersampling for the lettering
W_ATL, H_ATL = 2048, 1024
FONT = '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf'
CELL_W, CELL_H = 22.6, 17.0                    # mainpanel_geom RWP cell_w / cell_h
LENS_W = CELL_W - 0.4                          # build_mainpanel: lens box -CW/2+0.2 .. CW/2-0.2
HALF_H = CELL_H / 2 - 0.3 - 0.55               # upper lens 0.55 .. CH/2-0.3, lower mirrored
FULL_H = CELL_H - 0.6
RWP_LEG = [('full', 'LH_ENG_FIRE', 'LH ENG|FIRE'),
           (('L_OIL_PRS', 'L OIL PRS'), ('BAT_1_OVHT', 'BAT 1 OVHT')),
           (('OXYGEN', 'OXYGEN'), ('APU_FIRE', 'APU FIRE')),
           (('CAB_ALT', 'CAB ALT'), ('GAL_FIRE', 'GAL FIRE')),
           (('T_O_CONF', 'T/O CONF'), None),
           (('PFD', 'PFD'), ('LAV_FIRE', 'LAV FIRE')),
           (('DOORS', 'DOORS'), ('CARG_FIRE', 'CARG FIRE')),
           (('R_OIL_PRS', 'R OIL PRS'), ('BAT_2_OVHT', 'BAT 2 OVHT')),
           ('full', 'RH_ENG_FIRE', 'RH ENG|FIRE')]
# colours (sRGB)
LENS_UNLIT = (40, 33, 35)                      # smoked dark-red lens, unlit (v2.8 M_RWP_Lens 0.035 / 0.028 / 0.03 linear)
LEG_UNLIT = (128, 116, 116)                    # dead-front lettering: light warm grey (v2.8: 0.10 linear = 89 sRGB - unreadable)
LENS_LIT = (70, 6, 5)                          # lit: dim red glow over the whole lens
LEG_LIT = (255, 72, 52)                        # lit lettering
HALO_LIT = (150, 20, 14)                       # soft glow round the lit letters


def lens_list():
    out = []
    for lg in RWP_LEG:
        if lg[0] == 'full':
            out.append((lg[1], lg[2], 'full'))
        else:
            for sg in lg:
                out.append((sg[0], sg[1], 'half') if sg else ('SPARE', '', 'half'))
    return out


def text_layer(txt, wpx, hpx, cap_mm, ss=SS):
    """white-on-black lettering mask, wpx x hpx, centred; lines split at '|'"""
    W, H = wpx * ss, hpx * ss
    m = Image.new('L', (W, H), 0)
    if not txt:
        return m.resize((wpx, hpx), Image.LANCZOS)
    d = ImageDraw.Draw(m)
    lines = txt.split('|')
    cap_px = cap_mm * PXMM * ss
    f = ImageFont.truetype(FONT, 100)
    capH = f.getbbox('H')[3] - f.getbbox('H')[1]
    size = int(round(100 * cap_px / capH))
    maxw = (LENS_W - 2.4) * PXMM * ss
    font = ImageFont.truetype(FONT, size)
    widths = [font.getlength(ln) for ln in lines]
    sx = min(1.0, maxw / max(widths))                       # condense a long line (as text_vfm wmax)
    pitch = cap_px * 1.6
    y0 = H / 2 - (len(lines) - 1) * pitch / 2
    for k, ln in enumerate(lines):
        w = int(widths[k]) + 4 * ss
        tl = Image.new('L', (w, int(cap_px * 2.2)), 0)
        bb = font.getbbox('H')
        ImageDraw.Draw(tl).text((2 * ss, int(cap_px * 0.6) - bb[1]), ln, font=font, fill=255)
        if sx < 1.0:
            tl = tl.resize((max(1, int(w * sx)), tl.height), Image.LANCZOS)
        cy = y0 + k * pitch
        m.paste(255, (int(W / 2 - tl.width / 2), int(cy - cap_px * 0.6 - cap_px / 2)), tl)
    return m.resize((wpx, hpx), Image.LANCZOS)


def main(out):
    lenses = lens_list()
    unlit = Image.new('RGB', (W_ATL, H_ATL), LENS_UNLIT)
    lit = Image.new('RGB', (W_ATL, H_ATL), (0, 0, 0))
    hw, hh, fh = int(round(LENS_W * PXMM)), int(round(HALF_H * PXMM)), int(round(FULL_H * PXMM))
    pad = 8
    slots = {}
    # row 0: the two full-height fire cells; then the half lenses, 4 per row
    place = []
    fulls = [e for e in lenses if e[2] == 'full']; halves = [e for e in lenses if e[2] == 'half']
    for i, e in enumerate(fulls):
        place.append((e, pad + i * (hw + 2 * pad), pad, fh))
    for i, e in enumerate(halves):
        place.append((e, pad + (i % 4) * (hw + 2 * pad), pad + fh + 2 * pad + (i // 4) * (hh + 2 * pad), hh))
    for (key, txt, kind), x, y, h in place:
        assert x + hw + pad <= W_ATL and y + h + pad <= H_ATL, (key, x, y)
        cap = 3.0 if kind == 'full' else 2.6
        mask = text_layer(txt, hw, h, cap)
        # unlit: lens + grey lettering
        cell_u = Image.new('RGB', (hw, h), LENS_UNLIT)
        cell_u.paste(Image.new('RGB', (hw, h), LEG_UNLIT), (0, 0), mask)
        # lit: dim glow, halo, bright lettering
        cell_l = Image.new('RGB', (hw, h), LENS_LIT if txt else (0, 0, 0))
        if txt:
            halo = mask.filter(ImageFilter.GaussianBlur(0.35 * PXMM))
            cell_l.paste(Image.new('RGB', (hw, h), HALO_LIT), (0, 0), halo.point(lambda v: int(v * 0.7)))
            cell_l.paste(Image.new('RGB', (hw, h), LEG_LIT), (0, 0), mask)
        # bleed the cell edge colour into the padding (mipmaps)
        for img, cell in ((unlit, cell_u), (lit, cell_l)):
            img.paste(cell.resize((hw + 2 * pad, h + 2 * pad), Image.NEAREST), (x - pad, y - pad))
            img.paste(cell, (x, y))
        slots[key] = (x, y, hw, h, kind)
    uv = {k: [round(x0 / W_ATL, 6), round(1 - (y0 + h) / H_ATL, 6), round((x0 + w) / W_ATL, 6), round(1 - y0 / H_ATL, 6)]
          for k, (x0, y0, w, h, kind) in slots.items()}
    os.makedirs(out, exist_ok=True)
    unlit.save(os.path.join(out, 'DO328_RWP_UNLIT_ALBD.PNG'), optimize=True)
    lit.save(os.path.join(out, 'DO328_RWP_LIT_EMIS.PNG'), optimize=True)
    json.dump({'uv': uv, 'px_per_mm': PXMM, 'lens_w': LENS_W, 'half_h': HALF_H, 'full_h': FULL_H}, open(os.path.join(out, 'rwp_atlas.json'), 'w'), indent=1)
    for nm, slot in (('DO328_RWP_UNLIT_ALBD.PNG', 'MTL_BITMAP_DECAL0'), ('DO328_RWP_LIT_EMIS.PNG', 'MTL_BITMAP_EMISSIVE')):
        open(os.path.join(out, nm + '.xml'), 'w').write('<BitmapConfiguration>\n\t<BitmapSlot>%s</BitmapSlot>\n\t<ForceNoAlpha>true</ForceNoAlpha>\n'
                                                       '</BitmapConfiguration>\n' % slot)
    return uv


if __name__ == '__main__':
    print(json.dumps(main(sys.argv[1] if len(sys.argv) > 1 else '.'), indent=0)[:2000])
