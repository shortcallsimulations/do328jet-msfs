# DO328JET interior LODs - headless Chromium driver for lodview.html (WebGL2 via SwiftShader).
#   from lodrun import View;  with View(root) as v: v.load('int', 'int_pos.f32', 'int_mat.u16', mats); cnt = v.vis(cams, 'int', 'ext'); v.shot(cam, ['ext','int'], 'a.png')
# root = folder served over http (the .f32 / .u16 files are fetched relative to it).  Camera: dict(eye, at, fov (vertical deg), w, h).
import base64, http.server, json, os, shutil, socketserver, threading
import numpy as np
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))

# Blender axes (BL +left, STA aft, WL up) -> glTF (x = BL, y = WL - 2.5, z = 9.887 - STA)
def g(bl, sta, wl):
    return [float(bl), float(wl - 2.5), float(9.887 - sta)]


class View:
    def __init__(self, root):
        self.root = root
        shutil.copy(os.path.join(HERE, 'lodview.html'), os.path.join(root, 'lodview.html'))

    def __enter__(self):
        root = self.root
        class Q(http.server.SimpleHTTPRequestHandler):
            def __init__(s, *a, **k): super().__init__(*a, directory=root, **k)
            def log_message(s, *a): pass
        self.srv = socketserver.ThreadingTCPServer(('127.0.0.1', 0), Q); port = self.srv.server_address[1]
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.pw = sync_playwright().start()
        self.b = self.pw.chromium.launch(args=['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist', '--enable-unsafe-swiftshader',
                                               '--js-flags=--max-old-space-size=8192'])
        self.pg = self.b.new_page(); self.errs = []
        self.pg.on('pageerror', lambda e: self.errs.append(str(e)))
        self.pg.on('console', lambda m: self.errs.append(m.text) if m.type == 'error' else None)
        self.pg.set_default_timeout(0)
        self.pg.goto(f'http://127.0.0.1:{port}/lodview.html'); self.pg.wait_for_function('window.__ready === true')
        return self

    def __exit__(self, *a):
        self.b.close(); self.pw.stop(); self.srv.shutdown()

    def load(self, name, pos, mat, mats):
        return self.pg.evaluate('([a, b, c, d]) => window.load(a, b, c, d)', [name, pos, mat, mats])

    def unload(self, name):
        self.pg.evaluate('(n) => window.unload(n)', name)

    def vis(self, cams, set_i, set_e=None):
        b64 = self.pg.evaluate('([c, i, e]) => window.vis(c, i, e)', [cams, set_i, set_e])
        return np.frombuffer(base64.b64decode(b64), np.uint32)

    def shot(self, cam, sets, path):
        url = self.pg.evaluate('([c, s]) => window.shot(c, s)', [cam, sets])
        open(path, 'wb').write(base64.b64decode(url.split(',', 1)[1]))
        return path
