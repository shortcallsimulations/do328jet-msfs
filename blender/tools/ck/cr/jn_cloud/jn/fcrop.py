import sys, json
sys.path.insert(0, 'jn'); from crops import gridcrop
from PIL import Image
# feature crops: name -> {cam: (u, v, halfwidth)}
F = json.loads(sys.argv[1]); name = sys.argv[2]
tiles = []
for k, (u, v, hw) in F.items():
    hh = int(hw*0.7); box = [int(u-hw), int(v-hh), int(u+hw), int(v+hh)]; s = 380/(2*hw)
    gridcrop(k, box, s, 'jn/f_%s_%s.png' % (name, k), [(u, v, (0, 255, 0))])
    tiles.append((k, Image.open('jn/f_%s_%s.png' % (name, k))))
W = sum(t.width for _, t in tiles)+8*len(tiles); H = max(t.height for _, t in tiles)+20
im = Image.new('RGB', (W, H), (255, 255, 255)); x = 0
from PIL import ImageDraw; d = ImageDraw.Draw(im)
for k, t in tiles: im.paste(t, (x, 20)); d.text((x+4, 4), k, fill=(0, 0, 0)); x += t.width+8
im.save('jn/f_%s.png' % name)
