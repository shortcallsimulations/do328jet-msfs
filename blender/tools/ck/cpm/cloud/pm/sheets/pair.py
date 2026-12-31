# photo | render pairs for the cabin photo-match sheets (outputs only - photo content)
import json, sys
from PIL import Image, ImageDraw, ImageFont
P = '/mnt/user-data/uploads/DO328 Jet/Cabin/'; R = '/mnt/user-data/uploads/do328jet/blender/review/_jpg/cpm1/'
idx = json.load(open('/home/claude/do328/cabin/photo_index.json'))
FB = '/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf'
def pair(name, h=520):
    ph = Image.open(P + idx[name[1:3]][0]).convert('RGB'); r = Image.open(R + 'main_%s.jpg' % name).convert('RGB')
    w1 = int(ph.width * h / ph.height); ph = ph.resize((w1, h), Image.LANCZOS)
    w2 = int(r.width * h / r.height); r = r.resize((w2, h), Image.LANCZOS)
    c = Image.new('RGB', (w1 + w2 + 6, h), (20, 20, 22)); c.paste(ph, (0, 0)); c.paste(r, (w1 + 6, 0))
    d = ImageDraw.Draw(c); f = ImageFont.truetype(FB, 18)
    for x, t in ((0, 'photo %s' % name[1:3]), (w1 + 6, 'model v1.13')):
        d.rectangle([x, 0, x + 140, 26], fill=(0, 0, 0)); d.text((x + 6, 3), t, font=f, fill=(255, 220, 0))
    return c
if __name__ == '__main__':
    for n in sys.argv[1:]:
        pair(n).save('/tmp/claude-0/-home-claude/9a9a11ca-cdee-517c-b2bc-673d66746a0b/scratchpad/pair_%s.jpg' % n, quality=85)
