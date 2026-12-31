# YOKE texture set - finish: copy the UV_TEX map + the set props (tex_set_uv, tex_slots) of the 6 YOKE objects from the UV review copy
# (yk_uv_build.py output) into a base .blend, after proving the meshes are identical (vertex positions, loop -> vertex order).  Nothing
# else changes (fingerprint of every other object before / after).  Background; saves a copy; the base is never written.
#   blender -b <base.blend> --python yk_finish.py -- <base.blend> <donor yk_uv.blend> <out.blend>
import bpy, sys, os, json, time, hashlib, traceback, numpy as np
a = sys.argv[sys.argv.index('--') + 1:]; BASE, DONOR, OUT = a[:3]
D = bpy.data; R = {'t0': time.strftime('%H:%M:%S'), 'problems': [], 'objects': {}}
NAMES = ['CKPT_Yoke_L', 'CKPT_Yoke_R', 'CKPT_Column_L', 'CKPT_Column_R', 'CKPT_StickShaker_L', 'CKPT_StickShaker_R']
def md5f(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
def geo(me):
    co = np.zeros(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co)
    lv = np.zeros(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', lv)
    return (len(me.vertices), len(me.loops), len(me.polygons), hashlib.md5(np.round(co, 5).tobytes()).hexdigest(), hashlib.md5(lv.tobytes()).hexdigest())
def fp(o):
    if o.type != 'MESH': return (o.type, tuple(round(x, 5) for r in o.matrix_world for x in r))
    me = o.data; return geo(me) + (tuple(m.name if m else '' for m in me.materials), tuple(sorted(u.name for u in me.uv_layers)),
                                   tuple(sorted((k, str(o[k])) for k in o.keys())))
try:
    R['base_md5'] = md5f(BASE); R['src_md5'] = md5f(D.filepath); R['donor_md5'] = md5f(DONOR)
    if R['base_md5'] != R['src_md5']: R['problems'].append('opened file is not the base')
    FP0 = {o.name: fp(o) for o in D.objects if o.library is None}
    before = {k: set(getattr(D, k).keys()) for k in ('objects', 'meshes', 'materials', 'images', 'node_groups', 'textures', 'collections')}
    with D.libraries.load(DONOR, link=False) as (src, dst): dst.objects = list(NAMES)
    donors = {n: o for n, o in zip(NAMES, dst.objects)}
    for n in NAMES:
        o = D.objects[n]; d_ = donors[n]
        if o.data.uv_layers.get('UV_TEX') is not None: R['problems'].append(n + ': base has UV_TEX'); continue
        if geo(o.data) != geo(d_.data): R['problems'].append(n + ': mesh differs from the donor'); continue
        du = d_.data.uv_layers.get('UV_TEX')
        if du is None: R['problems'].append(n + ': donor has no UV_TEX'); continue
        uv = np.zeros(len(d_.data.loops) * 2, np.float32); du.data.foreach_get('uv', uv)
        act = o.data.uv_layers.active.name if o.data.uv_layers.active else None
        nl = o.data.uv_layers.new(name='UV_TEX'); nl.data.foreach_set('uv', uv)
        if act is not None: o.data.uv_layers.active = o.data.uv_layers[act]       # the base's active map stays active
        for k in ('tex_set_uv', 'tex_slots'):
            if k in d_.keys(): o[k] = list(d_[k]) if k == 'tex_slots' else d_[k]
        R['objects'][n] = {'loops': len(o.data.loops), 'uv_md5': hashlib.md5(uv.tobytes()).hexdigest(), 'props': {k: str(o[k])[:90] for k in ('tex_set_uv', 'tex_slots') if k in o.keys()}}
    # remove everything the load brought in
    for k in ('objects', 'meshes', 'materials', 'images', 'node_groups', 'textures', 'collections'):
        coll = getattr(D, k); new = [x for x in coll.keys() if x not in before[k]]
        for nm in new: coll.remove(coll[nm])
        R.setdefault('removed_imports', {})[k] = len(new)
    FP1 = {o.name: fp(o) for o in D.objects if o.library is None}
    ch = sorted(n for n in set(FP0) | set(FP1) if FP0.get(n) != FP1.get(n)); R['changed'] = ch
    if set(ch) - set(NAMES): R['problems'].append('other objects changed: %r' % sorted(set(ch) - set(NAMES))[:10])
    for n in NAMES:
        if FP0[n][:5] != FP1[n][:5] or FP0[n][5] != FP1[n][5]: R['problems'].append(n + ': geometry / materials changed')
    if not R['problems']:
        bpy.ops.wm.save_as_mainfile(filepath=OUT, copy=True, compress=True, relative_remap=False); R['out'] = OUT; R['out_md5'] = md5f(OUT)
except Exception:
    R['problems'].append(traceback.format_exc()[-2500:])
R['t1'] = time.strftime('%H:%M:%S')
json.dump(R, open(os.path.splitext(OUT)[0] + '.json', 'w'), indent=1)
print('YK_FINISH', R['problems'])
