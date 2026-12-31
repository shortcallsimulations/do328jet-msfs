
import bpy, sys, json, numpy as np
a = sys.argv[sys.argv.index('--') + 1:]
out = {}
for n in ('CKPT_SideWallFwd_L', 'CKPT_SillBand_L', 'CKPT_BandFill_L'):
    o = bpy.data.objects.get(n)
    if o: out[n] = [list(o.matrix_world @ v.co) for v in o.data.vertices]
json.dump(out, open(a[0], 'w'))
