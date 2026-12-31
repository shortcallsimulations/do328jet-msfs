import json, sys
sys.path.insert(0, '/home/claude/do328/pm')
import importlib.util
spec = importlib.util.spec_from_file_location('r15views', '/home/claude/do328/r15/views.py'); V15 = importlib.util.module_from_spec(spec); spec.loader.exec_module(V15)
from views import view as pview
from cams import load
C = load()
EXTRA = [
    V15.view('visorL', (0.36, 4.02, 3.10), (0.84, 4.22, 3.10), 18),
    V15.view('readL', (0.40, 4.16, 3.06), (0.60, 4.00, 3.33), 22),
    V15.view('pbrakeR', (-0.30, 3.70, 2.66), (-0.11, 3.47, 2.47), 45),
    V15.view('visorR', (-0.36, 4.02, 3.10), (-0.84, 4.22, 3.10), 18),
]
u = pview('uhqped', C['uhq'][0], regions=[('ped', (2095, 2103, 3841, 3825))], scale=1.0, hide=['CKPT_EFB', 'CKPT_Observer'], modes=('ev',))
tag = sys.argv[1]; out = sys.argv[2]
views = V15.VIEWS + EXTRA + ([u] if tag != 'quick' else [])
json.dump({'out': out, 'views': views, 'light_w': 3.0}, open('pm_r15_%s.json' % tag, 'w'))
print(tag, [v['name'] for v in views])
