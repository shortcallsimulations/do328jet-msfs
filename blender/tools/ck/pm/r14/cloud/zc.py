import sys
from PIL import Image, ImageDraw
im = Image.open('ph/dcp_centre.jpg').convert('RGB')
def crop(box, sc, out, gs=10, lab=50):
    c = im.crop(box).resize((int((box[2]-box[0])*sc), int((box[3]-box[1])*sc)), Image.NEAREST if sc >= 4 else Image.LANCZOS); d = ImageDraw.Draw(c)
    for x in range((box[0]//gs+1)*gs, box[2], gs):
        X = (x-box[0])*sc; d.line([(X, 0), (X, 10 if x % lab == 0 else 5)], fill=(255, 0, 0))
        if x % lab == 0: d.text((X+1, 11), str(x), fill=(255, 0, 0))
    for y in range((box[1]//gs+1)*gs, box[3], gs):
        Y = (y-box[1])*sc; d.line([(0, Y), (10 if y % lab == 0 else 5, Y)], fill=(255, 0, 0))
        if y % lab == 0: d.text((12, Y-5), str(y), fill=(255, 0, 0))
    c.save(out, quality=92)
def sheet(boxes, sc, out):
    ims = []
    for b in boxes:
        crop(b, sc, '/tmp/_c.jpg'); ims.append(Image.open('/tmp/_c.jpg').copy())
    W = max(i.width for i in ims); H = sum(i.height + 6 for i in ims)
    S = Image.new('RGB', (W, H), (255, 255, 255)); y = 0
    for i in ims: S.paste(i, (0, y)); y += i.height + 6
    S.save(out, quality=92)
if __name__ == '__main__':
    import json; boxes = json.loads(sys.argv[1]); sheet(boxes, float(sys.argv[2]), sys.argv[3])
