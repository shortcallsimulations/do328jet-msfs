# side-by-side / blend sheet: python3 cmp.py <photo> <out.jpg> <render> [render ...]   (each row: render | 50 % blend with the photo)
import sys
from PIL import Image, ImageDraw, ImageFont
ph = Image.open(sys.argv[1]).convert('RGB'); out = sys.argv[2]; rs = sys.argv[3:]
w = 720; h = int(ph.height * w / ph.width); P = ph.resize((w, h), Image.LANCZOS)
F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf', 18)
sheet = Image.new('RGB', (w * 2, h * (len(rs) + 1)), (0, 0, 0)); sheet.paste(P, (0, 0))
for i, r in enumerate(rs):
    R = Image.open(r).convert('RGB').resize((w, h), Image.LANCZOS)
    sheet.paste(R, (0, h * (i + 1))); sheet.paste(Image.blend(P, R, 0.5), (w, h * (i + 1)))
    ImageDraw.Draw(sheet).text((6, h * (i + 1) + 4), r.split('/')[-1], font=F, fill=(255, 255, 0))
sheet.save(out, quality=85)
