# one review view per Blender process (EEVEE background renders die after the first view while the GPU is shared, cpm5 r2)
#   blender -b <file.blend> --factory-startup --python _rend_one.py -- <views.json> <out_dir> <tag> <view name>
import sys, json, os
a = sys.argv[sys.argv.index('--') + 1:]; VJ, OUT, TAG, NAME = a[0], a[1], a[2], a[3]
A = json.load(open(VJ)); A['views'] = [v for v in A['views'] if v['name'] == NAME]
if not A['views']: raise SystemExit('view not found: ' + NAME)
tmp = os.path.join(OUT, '_v_%s_%s.json' % (TAG, NAME)); os.makedirs(OUT, exist_ok=True); json.dump(A, open(tmp, 'w'), indent=1)
sys.argv = sys.argv[:sys.argv.index('--') + 1] + [tmp, OUT, TAG]
SRC = r"C:\dev\do328jet\blender\tools\ck\cab\_cab_rend_bg.py"
exec(compile(open(SRC, encoding='utf-8').read(), SRC, 'exec'))
