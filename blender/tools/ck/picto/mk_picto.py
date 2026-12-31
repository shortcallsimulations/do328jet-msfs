# DO328_CAB_PICTO_ALBD.PNG - emergency-equipment pictogram tiles (red on white), 1024 x 1024, 4 x 4 grid of 256 px tiles
# tile 0 PBE (smoke hood), 1 first aid, 2 fire extinguisher, 3 flashlight, 4 arrow (down)
from PIL import Image, ImageDraw
S = 4; T = 256 * S; N = 4
RED = (196, 22, 32); GREY = (150, 150, 150); WHITE = (246, 246, 242)
img = Image.new('RGB', (T * N, T * N), WHITE)
def tile(k):
    t = Image.new('RGB', (T, T), WHITE); d = ImageDraw.Draw(t); return t, d
def border(d, r=26 * S, w=6 * S, col=RED):
    d.rounded_rectangle((w // 2 + 6 * S, w // 2 + 6 * S, T - w // 2 - 6 * S, T - w // 2 - 6 * S), radius=r, outline=col, width=w)
def put(k, t):
    img.paste(t, ((k % N) * T, (k // N) * T))
# 0 PBE (smoke hood, side view): hood blob, front visor, neck seal + shoulders
t, d = tile(0); border(d)
cx = T // 2
d.ellipse((cx - 70 * S, 40 * S, cx + 58 * S, 178 * S), fill=RED)                     # hood
d.polygon([(cx - 92 * S, 222 * S), (cx - 70 * S, 168 * S), (cx + 52 * S, 168 * S), (cx + 92 * S, 222 * S)], fill=RED)   # shoulders
d.ellipse((cx - 4 * S, 82 * S, cx + 52 * S, 138 * S), fill=WHITE)                   # visor (front = right)
d.ellipse((cx + 36 * S, 136 * S, cx + 62 * S, 160 * S), fill=RED)                    # breathing valve
d.rectangle((cx - 60 * S, 160 * S, cx + 46 * S, 170 * S), fill=WHITE)                # neck seal line
put(0, t)
# 1 first aid: red cross
t, d = tile(1); border(d)
a, b = 34 * S, 86 * S
d.rectangle((cx - a, cx - b, cx + a, cx + b), fill=RED); d.rectangle((cx - b, cx - a, cx + b, cx + a), fill=RED)
put(1, t)
# 2 fire extinguisher: body, shoulder, valve, handle, hose
t, d = tile(2); border(d)
d.rounded_rectangle((cx - 40 * S, 92 * S, cx + 40 * S, 222 * S), radius=34 * S, fill=RED)      # body
d.rectangle((cx - 14 * S, 64 * S, cx + 14 * S, 96 * S), fill=RED)                                # neck / valve
d.polygon([(cx - 14 * S, 62 * S), (cx + 54 * S, 44 * S), (cx + 58 * S, 56 * S), (cx + 10 * S, 74 * S)], fill=RED)   # lever
d.line([(cx + 12 * S, 70 * S), (cx + 62 * S, 82 * S), (cx + 70 * S, 150 * S)], fill=RED, width=12 * S)               # hose
d.polygon([(cx + 62 * S, 146 * S), (cx + 80 * S, 146 * S), (cx + 76 * S, 176 * S), (cx + 66 * S, 176 * S)], fill=RED)  # nozzle
d.rectangle((cx - 28 * S, 128 * S, cx + 28 * S, 168 * S), outline=WHITE, width=6 * S)            # label band
put(2, t)
# 3 flashlight: body + head + beam rays
t, d = tile(3); border(d)
d.rounded_rectangle((52 * S, 112 * S, 148 * S, 146 * S), radius=10 * S, fill=RED)                  # body
d.polygon([(146 * S, 104 * S), (176 * S, 90 * S), (176 * S, 168 * S), (146 * S, 154 * S)], fill=RED)  # head
for dy in (-40, 0, 40):
    d.line([(188 * S, (129 + dy * 0.35) * S), (222 * S, (129 + dy) * S)], fill=RED, width=9 * S)
d.rectangle((70 * S, 120 * S, 84 * S, 138 * S), fill=WHITE)                                         # switch
put(3, t)
# 4 arrow down (no border)
t, d = tile(4)
d.polygon([(cx - 96 * S, 70 * S), (cx + 96 * S, 70 * S), (cx, 196 * S)], fill=RED)
put(4, t)
img = img.resize((1024, 1024), Image.LANCZOS)
img.save('DO328_CAB_PICTO_ALBD.PNG'); print('ok')
