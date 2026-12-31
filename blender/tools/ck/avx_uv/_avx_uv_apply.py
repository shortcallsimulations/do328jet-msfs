# texture set 'AVX' apply (the author 2026-10-20 on avx_uv_review_r1: "Looks great"): LIVE session, from a timer - writes the approved UV_TEX
# (review copy dump _avx_uv_uvs.json) into the main file's objects by loop index (topology signature checked), sets tex_set / tex_master,
# guard GS_FGP['avx_uv_applied'].  Result -> _avx_uv_apply_result.json.  Does NOT save.
import bpy, json, os, hashlib, time, traceback
T = r"C:\dev\do328jet\blender\tools\ck\avx_uv"
def _run():
    R = {'t0': time.time()}
    try:
        g = bpy.data.objects['GS_FGP']
        if g.get('avx_uv_applied'): raise RuntimeError('already applied: %s' % g.get('avx_uv_applied'))
        D = json.load(open(os.path.join(T, '_avx_uv_uvs.json')))
        done = []; bad = []
        for n, e in D.items():
            o = bpy.data.objects.get(n)
            if o is None: bad.append((n, 'missing')); continue
            me = o.data; h = hashlib.md5(); h.update(str([len(p.vertices) for p in me.polygons]).encode()); h.update(str([l.vertex_index for l in me.loops]).encode())
            if h.hexdigest() != e['sig'] or len(me.loops) != e['loops']: bad.append((n, 'topology')); continue
        if bad: raise RuntimeError('pre-check failed: %s' % bad[:10])
        for n, e in D.items():
            o = bpy.data.objects[n]; me = o.data
            if me.users > 1: o.data = me = me.copy()
            lay = me.uv_layers.get('UV_TEX') or me.uv_layers.new(name='UV_TEX')
            lay.data.foreach_set('uv', e['uv']); me.uv_layers.active = lay
            o['tex_set'] = 'AVX'; o['tex_master'] = e['master']; done.append(n)
        g['avx_uv_applied'] = 'v0.90 2026-10-20 (avx_uv r1, _avx_uv_build f4268b42)'
        R['done'] = len(done); R['ok'] = True
    except Exception:
        R['err'] = traceback.format_exc()[-3000:]; R['ok'] = False
    R['t'] = round(time.time() - R['t0'], 2)
    json.dump(R, open(os.path.join(T, '_avx_uv_apply_result.json'), 'w'), indent=1)
    return None
bpy.app.timers.register(_run, first_interval=0.5)
