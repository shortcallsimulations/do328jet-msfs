# v0.85 previews: MFD MAP (TOC / BOD arc, green active leg, dashed track line), COMPASS format (FMS / LOC / preview / HDG fail), PFD
# speed-tape references.  python3 v085_shoot.py <out dir>
import http.server, os, socketserver, sys, threading, time
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
class Q(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k): super().__init__(*a, directory=HERE, **k)
    def log_message(self, *a): pass
srv = socketserver.TCPServer(('127.0.0.1', 0), Q); port = srv.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE_SV = ['PLANE HEADING DEGREES TRUE~95', 'GPS GROUND TRUE TRACK~100', 'GPS GROUND MAGNETIC TRACK~100', 'AUTOPILOT HEADING LOCK DIR:1~110',
           'AMBIENT WIND DIRECTION~300', 'AMBIENT WIND VELOCITY~39', 'AIRSPEED TRUE~284', 'AMBIENT TEMPERATURE~-12', 'ATC ID~SUS09']
BASE_LV = ['DO328_FMS_DTK=95', 'DO328_FMS_XTK=0.12', 'DO328_FMS_TO_ETE=19', 'DO328_FMS_FSD=2']
def mq(fmt, rng, alt, sel, sv=(), lv=(), to=18, extra=''):
    return (f'map.html?plan=lat&wid=1&nav=1{extra}&fmt={fmt}&rng={rng}&alt={alt}&sel={sel}&to={to}&sv=' + '|'.join(BASE_SV + list(sv)) + '&lv=' + ','.join(BASE_LV + list(lv)))
MAP = [
    ('map_climb25', mq(0, 2, 12650, 17000, ['VERTICAL SPEED~1800'])),                                     # 260 kt: 10.5 NM on 25 NM
    ('map_lcy10', mq(0, 1, 3740, 12000, ['VERTICAL SPEED~2600', 'GROUND VELOCITY~182'])),                 # London frame: 9.6 NM on 10 NM
    ('map_desc50', mq(0, 3, 21000, 11000, ['VERTICAL SPEED~-2000', 'GROUND VELOCITY~380'])),             # 31.7 NM on 50 NM
    ('map_level', mq(0, 2, 17000, 17000, ['VERTICAL SPEED~0'])),                                          # no arc
    ('map_des', mq(0, 3, 17000, 17000, ['VERTICAL SPEED~0'], extra='&des=2')),                           # designator scrolled to BRAVO
    ('plan_des', mq(1, 2, 17000, 17000, ['VERTICAL SPEED~0'], extra='&des=2')),
    ('plan25', mq(1, 2, 12650, 17000, ['VERTICAL SPEED~1800'])),
    ('cmp_fms', mq(2, 2, 12650, 17000, ['VERTICAL SPEED~1800'], ['DO328_FMS_XTK=-0.6', 'DO328_FMS_VDEV_ON=1', 'DO328_FMS_VDEV=120',
        'DO328_BRG1_SRC_1=2', 'DO328_FMS_TO_ID=1', 'DO328_FMS_TO_BRG=118', 'DO328_BRG2_SRC_1=3'])),
    ('cmp_loc', mq(2, 2, 3000, 3000, ['VERTICAL SPEED~-700', 'GROUND VELOCITY~245', 'NAV HAS NAV:1~1', 'NAV HAS LOCALIZER:1~1', 'NAV HAS GLIDE SLOPE:1~1',
        'NAV OBS:1~95', 'NAV CDI:1~-30', 'NAV GSI:1~35', 'NAV HAS DME:1~1', 'NAV DME:1~12.4', 'NAV IDENT:1~IKDVT', 'NAV TOFROM:1~1',
        'ADF SIGNAL:2~1', 'ADF ACTIVE FREQUENCY:2~350', 'ADF RADIAL:2~40'], ['DO328_NAVSRC_1=0', 'DO328_BRG2_SRC_1=1', 'DO328_BRG1_SRC_1=3'])),
    ('cmp_vor', mq(2, 2, 12650, 17000, ['VERTICAL SPEED~1800', 'NAV HAS NAV:1~1', 'NAV OBS:1~110', 'NAV CDI:1~50', 'NAV HAS DME:1~1',
        'NAV DME:1~280', 'GROUND VELOCITY~245', 'NAV IDENT:1~DVT', 'NAV TOFROM:1~1', 'NAV RADIAL:1~285', 'NAV HAS NAV:2~1', 'NAV RADIAL:2~60'],
        ['DO328_NAVSRC_1=0'])),
    ('cmp_prev', mq(2, 2, 12650, 17000, ['VERTICAL SPEED~1800', 'NAV HAS NAV:1~1', 'NAV OBS:1~120', 'NAV CDI:1~60', 'NAV HAS DME:1~1',
        'NAV DME:1~23.1', 'NAV IDENT:1~DVT', 'NAV HAS NAV:2~1', 'NAV RADIAL:2~250'], ['DO328_NAV_PREV_1=1', 'DO328_FMS_XTK=0.3'])),
    ('cmp_hdgfail', mq(2, 2, 12650, 17000, ['VERTICAL SPEED~1800'], ['DO328_AHRS_VALID_1=0'])),
]
REF = ['DO328_REF_V1=110', 'DO328_REF_VR=113', 'DO328_REF_V2=119', 'DO328_REF_VSEC=162', 'DO328_REF_VFLO=128', 'DO328_REF_VAPP=135']
PFD = [
    ('pfd_gnd', 'index.html?ias=104&sv=SIM ON GROUND~1&lv=' + ','.join(REF)),
    ('pfd_climb', 'index.html?ias=181&sv=FLAPS HANDLE INDEX~1&lv=' + ','.join(REF)),           # London frame: SEC at 162 with 181 kt
    ('pfd_appr', 'index.html?ias=150&sv=FLAPS HANDLE INDEX~3&lv=' + ','.join(REF)),
    ('pfd_vflch', 'index.html?ias=243&lv=DO328_FMA_VERT=9,DO328_FMS_SPD=250,' + ','.join(REF)),
    ('pfd_adcfail', 'index.html?ias=104&sv=SIM ON GROUND~1&lv=DO328_ADC_VALID_1=0,' + ','.join(REF)),
]
errs = []
with sync_playwright() as p:
    b = p.chromium.launch()
    for n, q in MAP + PFD:
        pg = b.new_page(viewport={'width': 768, 'height': 876}); pg.on('pageerror', lambda e, n=n: errs.append(n + ': ' + str(e)))
        pg.on('console', lambda m, n=n: errs.append(n + ': ' + m.text) if m.type == 'error' else None)
        pg.goto(f'http://127.0.0.1:{port}/{q}'); time.sleep(1.2); pg.screenshot(path=os.path.join(OUT, n + '.png')); pg.close()
    b.close()
print('errors:', errs[:8])
