# phone sheet helpers (outputs only; contains reference-photo crops -> never commit/package/publish)
from PIL import Image, ImageDraw, ImageFont
FB = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'; FR = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
def font(sz, bold=True): return ImageFont.truetype(FB if bold else FR, sz)
W = 1080
BG = (24, 26, 30); FG = (235, 235, 235); RED = (230, 40, 40); GRN = (40, 210, 90); YEL = (255, 205, 40)
def fit(im, w=W):
    s = w / im.width; return im.resize((w, int(round(im.height * s))), Image.LANCZOS), s
def tag(im, text, pos='tl'):
    d = ImageDraw.Draw(im); f = font(30); b = d.textbbox((0, 0), text, font=f); tw, th = b[2] - b[0], b[3] - b[1]
    x, y = {'tl': (10, 10), 'tr': (im.width - tw - 30, 10), 'bl': (10, im.height - th - 30)}[pos]
    d.rectangle([x, y, x + tw + 20, y + th + 20], fill=(0, 0, 0)); d.text((x + 10, y + 6), text, font=f, fill=FG); return im
def callout(im, n, xy, col=RED, r=24):
    d = ImageDraw.Draw(im); x, y = xy
    d.ellipse([x - r, y - r, x + r, y + r], fill=col, outline=(255, 255, 255), width=3)
    f = font(28); t = str(n); b = d.textbbox((0, 0), t, font=f)
    d.text((x - (b[2] - b[0]) / 2 - b[0], y - (b[3] - b[1]) / 2 - b[1]), t, font=f, fill=(255, 255, 255))
def wrap(d, text, f, maxw):
    out = []; line = ''
    for w in text.split(' '):
        t = (line + ' ' + w).strip()
        if d.textlength(t, font=f) <= maxw: line = t
        else: out.append(line); line = w
    out.append(line); return out
def textblock(lines, w=W, title=None):
    # lines: list of (n or None, text, colour)
    tmp = Image.new('RGB', (w, 10)); d = ImageDraw.Draw(tmp); f = font(30, False); fb = font(34)
    rows = []; h = 20
    if title: rows.append(('T', title)); h += 56
    for n, t, c in lines:
        L = wrap(d, t, f, w - 110); rows.append(('L', n, L, c)); h += 40 * len(L) + 22
    im = Image.new('RGB', (w, h + 10), BG); d = ImageDraw.Draw(im); y = 20
    for r in rows:
        if r[0] == 'T': d.text((24, y), r[1], font=fb, fill=YEL); y += 56; continue
        _, n, L, c = r
        if n is not None: callout(im, n, (50, y + 20), col=c, r=22)
        for i, l in enumerate(L): d.text((92, y + 40 * i), l, font=f, fill=FG)
        y += 40 * len(L) + 22
    return im
def header(title, sub):
    im = Image.new('RGB', (W, 150), (12, 40, 80)); d = ImageDraw.Draw(im)
    d.text((24, 18), title, font=font(46), fill=(255, 255, 255)); 
    y = 82
    for l in wrap(d, sub, font(28, False), W - 48): d.text((24, y), l, font=font(28, False), fill=(200, 215, 235)); y += 34
    return im.crop((0, 0, W, max(150, y + 12)))
def stack(parts, gap=8):
    h = sum(p.height for p in parts) + gap * (len(parts) - 1); out = Image.new('RGB', (W, h), BG); y = 0
    for p in parts: out.paste(p, ((W - p.width) // 2, y)); y += p.height + gap
    return out
