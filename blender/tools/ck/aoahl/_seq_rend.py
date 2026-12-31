# review sequences: renders the views of <views.json> whose <tag>_<name>.png is not in <out_dir> yet (resumable - a background EEVEE
# process may die after a view while the GPU is shared; the bat calls this again until every frame exists, then writes _seq_done.txt)
#   blender -b <file.blend> --factory-startup --python _seq_rend.py -- <views.json> <out_dir> <tag>
import sys, json, os
a = sys.argv[sys.argv.index('--') + 1:]; VJ, OUT, TAG = a[0], a[1], a[2]
os.makedirs(OUT, exist_ok=True)
A = json.load(open(VJ)); left = [v for v in A['views'] if not os.path.exists(os.path.join(OUT, '%s_%s.png' % (TAG, v['name'])))]
if not left:
    open(os.path.join(OUT, '_seq_done_%s.txt' % TAG), 'w').write('done\n'); raise SystemExit(0)
A['views'] = left; tmp = os.path.join(OUT, '_seq_%s_left.json' % TAG); json.dump(A, open(tmp, 'w'), indent=1)
sys.argv = sys.argv[:sys.argv.index('--') + 1] + [tmp, OUT, TAG]
SRC = r"C:\dev\do328jet\blender\tools\ck\cab\_cab_rend_bg.py"
exec(compile(open(SRC, encoding='utf-8').read(), SRC, 'exec'))
