# Render the current model (scene123: v1.23 interior + exterior) through a solved photo camera: lit, material-id and normal passes.
#   python3 render_ovl.py <cam.json> <out_prefix> [W H]
import json, sys, os, re, base64, numpy as np, shutil, http.server, socketserver, threading
from scipy.spatial.transform import Rotation as Rot
from playwright.sync_api import sync_playwright
camf, outp = sys.argv[1], sys.argv[2]
cj = json.load(open(camf)); par = cj['par']; W = int(cj.get('W', 2576)); H = int(cj.get('H', 1717))
f = par[0]; R = Rot.from_rotvec(par[3:6]).as_matrix(); C = np.array(par[6:9])
if 'cx' in cj: raise SystemExit('principal point offset not supported')
gb = lambda v: [float(v[0]), float(v[2] - 2.5), float(9.887 - v[1])]          # Blender point -> glTF
gd = lambda v: [float(v[0]), float(v[2]), float(-v[1])]                       # Blender direction -> glTF
eye = gb(C); fwd = gd(R[2]); up = gd(-R[1])
cam = dict(eye=eye, at=[eye[i] + fwd[i] for i in range(3)], up=up, fov=float(2 * np.degrees(np.arctan(H / 2 / f))), w=W, h=H, near=0.01, far=200, bg=[0, 0, 0])
S = '/tmp/claude-0/lod/scene123'; sc = json.load(open(os.path.join(S, 'scene.json')))
HIDE = re.compile(r'Glass|GLASS|WSOut|WSIn|Rain|Occluder|Invisible|EnvOcc')
def mats(lst):
    out = []
    for m in lst:
        m = dict(m); m['hide'] = bool(HIDE.search(m['name'])); out.append(m)
    return out
root = S; shutil.copy('lodview.html', os.path.join(root, 'lodview_ovl.html'))
class Q(http.server.SimpleHTTPRequestHandler):
    def __init__(s, *a, **k): super().__init__(*a, directory=root, **k)
    def log_message(s, *a): pass
srv = socketserver.ThreadingTCPServer(('127.0.0.1', 0), Q); port = srv.server_address[1]; threading.Thread(target=srv.serve_forever, daemon=True).start()
with sync_playwright() as pw:
    b = pw.chromium.launch(args=['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist', '--enable-unsafe-swiftshader', '--js-flags=--max-old-space-size=8192'])
    pg = b.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e))); pg.set_default_timeout(0)
    pg.goto(f'http://127.0.0.1:{port}/lodview_ovl.html'); pg.wait_for_function('window.__ready === true')
    pg.evaluate('([a,b,c,d]) => window.load(a,b,c,d)', ['ext', 'ext_pos.f32', 'ext_mat.u16', mats(sc['ext_mats'])])
    pg.evaluate('([a,b,c,d]) => window.load(a,b,c,d)', ['int', 'int_pos.f32', 'int_mat.u16', mats(sc['int_mats'])])
    for mode, nm in ((0, 'lit'), (1, 'mat'), (2, 'nrm')):
        c = dict(cam, mode=mode)
        url = pg.evaluate('([c, s]) => window.shot(c, s)', [c, [{'name': 'ext', 'tag': 1}, {'name': 'int', 'tag': 0}]])
        open('%s_%s.png' % (outp, nm), 'wb').write(base64.b64decode(url.split(',', 1)[1]))
    print('errs', errs[:3]); b.close()
srv.shutdown()
json.dump({'cam': cam, 'int_mats': [m['name'] for m in sc['int_mats']], 'ext_mats': [m['name'] for m in sc['ext_mats']]}, open(outp + '_meta.json', 'w'))
print('rendered', outp)
