# DO328JET step 2 - write the WINGS / TAIL / NACELLES layouts as UV map 'UV_TEX' (background).
#   REVIEW mode (default): opens the main file, writes UV_TEX on the set objects, saves a REVIEW COPY (save_as copy=True), never the main.
#   usage: blender -b <main.blend> --python _wtn_uv_apply.py -- <uv.npz> <review_copy.blend> <result.json>
# Guards: the main's md5 = the md5 the dump was made from; per object loop / polygon counts and loop vertex order = the dump;
# no UV map on these objects yet; exact float32 read-back.
import bpy, sys, json, hashlib, numpy as np
a = sys.argv[sys.argv.index('--') + 1:]; NPZ, OUTB, RJ = a[0], a[1], a[2]
d = np.load(NPZ); names = [str(n) for n in d['NAMES']]; OL = d['OL']; UV = d['UV'].astype(np.float32); LVd = d['LV_LOCAL']; OP = d['OP']
R = {'npz': NPZ, 'file': bpy.data.filepath, 'problems': []}
h = hashlib.md5()
with open(bpy.data.filepath, 'rb') as f:
    for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
R['main_md5'] = h.hexdigest()
if R['main_md5'] != str(d['MAIN_MD5']): R['problems'].append('main md5 %s != dump %s' % (R['main_md5'], str(d['MAIN_MD5'])))
if not np.isfinite(UV).all(): R['problems'].append('non-finite UVs')
for i, n in enumerate(names):
    o = bpy.data.objects.get(n)
    if o is None: R['problems'].append('missing ' + n); continue
    me = o.data
    if len(me.loops) != OL[i + 1] - OL[i] or len(me.polygons) != OP[i + 1] - OP[i]: R['problems'].append('count ' + n); continue
    lv = np.zeros(len(me.loops), np.int64); me.loops.foreach_get('vertex_index', lv)
    if not np.array_equal(lv, LVd[OL[i]:OL[i + 1]]): R['problems'].append('loop order ' + n)
    if len(me.uv_layers): R['problems'].append('has uv layers ' + n)
if not R['problems']:
    for i, n in enumerate(names):
        me = bpy.data.objects[n].data; lay = me.uv_layers.new(name='UV_TEX'); uv = UV[OL[i]:OL[i + 1]]
        lay.data.foreach_set('uv', uv.ravel()); me.uv_layers.active = lay
        back = np.zeros(len(me.loops) * 2, np.float32); lay.data.foreach_get('uv', back)
        if not np.array_equal(back, uv.ravel()): R['problems'].append('readback ' + n)
    if not R['problems'] and OUTB != '-':
        bpy.ops.wm.save_as_mainfile(filepath=OUTB, copy=True); R['saved_copy'] = OUTB
        h2 = hashlib.md5()
        with open(OUTB, 'rb') as f:
            for ch in iter(lambda: f.read(1 << 20), b''): h2.update(ch)
        R['base_md5'] = R['main_md5']; R['new_md5'] = h2.hexdigest()     # keys the live swap (_ltx_swap.py) checks
R['ok'] = not R['problems']; R['objects'] = len(names)
json.dump(R, open(RJ, 'w'), indent=1)
print('WTN_UV_APPLY', R['ok'])
