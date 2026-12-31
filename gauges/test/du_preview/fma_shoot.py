# PFD FMA strip preview: python3 fma_shoot.py <out png>
import http.server, os, socketserver, sys, threading, time
from playwright.sync_api import sync_playwright
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = sys.argv[1]
class Q(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k): super().__init__(*a, directory=HERE, **k)
    def log_message(self, *a): pass
srv = socketserver.TCPServer(('127.0.0.1', 0), Q); port = srv.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start()
SC = [('VFLCH + VPTH VASL', 'DO328_FMA_LAT=5,DO328_FMA_VERT=9,DO328_FMA_VERT_ARM=12,DO328_AP_ALT_SET=1,DO328_FMA_AP=1'),
      ('VPTH + VASL', 'DO328_FMA_LAT=5,DO328_FMA_VERT=12,DO328_FMA_VERT_ARM=4,DO328_AP_ALT_SET=1,DO328_FMA_AP=1'),
      ('FLCH + ASEL', 'DO328_FMA_LAT=1,DO328_FMA_VERT=5,DO328_FMA_VERT_ARM=1,DO328_AP_ALT_SET=1,DO328_FMA_AP=1')]
tiles = []; errs = []
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={'width': 768, 'height': 876}); pg.on('pageerror', lambda e: errs.append(str(e)))
    for n, lv in SC:
        pg.goto(f'http://127.0.0.1:{port}/index.html?lv={lv}&alt=11494&ias=227'); time.sleep(0.6)
        open('/tmp/_f.png', 'wb').write(pg.screenshot(clip={'x': 150, 'y': 0, 'width': 618, 'height': 150})); tiles.append((n, Image.open('/tmp/_f.png').copy()))
    b.close()
im = Image.new('RGB', (618, len(tiles) * 172), (40, 40, 40)); d = ImageDraw.Draw(im)
for i, (n, t) in enumerate(tiles): d.text((6, i * 172 + 4), n, fill=(255, 255, 0)); im.paste(t, (0, i * 172 + 20))
im.save(OUT); print('errors:', errs[:3])
