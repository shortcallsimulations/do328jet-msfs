# dump UV_TEX of the two exit hatches to .npy (for a copy-to-copy comparison).  usage: blender -b <file> --python _uvdump.py -- <out_prefix>
import bpy, sys, numpy as np
P = sys.argv[sys.argv.index('--') + 1]
for n in ('HATCH_TypeIII_L', 'HATCH_TypeIII_R'):
    me = bpy.data.objects[n].data; a = np.empty(len(me.loops) * 2, np.float64); me.uv_layers['UV_TEX'].data.foreach_get('uv', a)
    np.save('%s_%s.npy' % (P, n), a)
