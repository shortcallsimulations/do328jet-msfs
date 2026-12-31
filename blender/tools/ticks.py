from PIL import Image, ImageDraw, ImageEnhance
def ticks(photo, box, k, out, step=10, enh=1.0):
    im = Image.open(photo).convert('RGB').crop(box)
    if enh != 1.0: im = ImageEnhance.Contrast(im).enhance(enh)
    W, H = im.size; c = Image.new('RGB', (W*k+60, H*k+40), (255, 255, 255)); c.paste(im.resize((W*k, H*k), Image.LANCZOS), (40, 20))
    d = ImageDraw.Draw(c)
    for x in range(box[0]-box[0] % step+step, box[2], step):
        X = 40+(x-box[0])*k; L = 10 if x % 50 == 0 else 5
        d.line([(X, 20-L), (X, 20)], fill=(255, 0, 0)); d.line([(X, 20+H*k), (X, 20+H*k+L)], fill=(255, 0, 0))
        if x % 50 == 0: d.text((X-10, 20+H*k+10), str(x), fill=(255, 0, 0)); d.text((X-10, 0), str(x), fill=(255, 0, 0))
    for y in range(box[1]-box[1] % step+step, box[3], step):
        Y = 20+(y-box[1])*k; L = 10 if y % 50 == 0 else 5
        d.line([(40-L, Y), (40, Y)], fill=(0, 0, 255)); d.line([(40+W*k, Y), (40+W*k+L, Y)], fill=(0, 0, 255))
        if y % 50 == 0: d.text((2, Y-5), str(y), fill=(0, 0, 255))
    c.save(out)
