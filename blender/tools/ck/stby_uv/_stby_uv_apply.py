# texture set 'STBY' apply (the author 2026-10-20 on stby_uv_review_r1: "Apply, keep 2048"): LIVE session, from a timer - writes the approved
# UV_TEX (review copy dump _stby_uv_uvs.json) into the main file's objects by loop index (topology signature checked), sets tex_set /
# tex_master, guard CKPT_StbyADI['stby_uv_applied'].  Result -> _stby_uv_apply_result.json.  Does NOT save.
import bpy, json, os, hashlib, time, traceback
T = r"C:\dev\do328jet\blender\tools\ck\stby_uv"
def _run():
    R = {'t0': time.time()}
    try:
        g = bpy.data.objects['CKPT_StbyADI']
        if g.get('stby_uv_applied'): raise RuntimeError('already applied: %s' % g.get('stby_uv_applied'))
        D = json.load(open(os.path.join(T, '_stby_uv_uvs.json')))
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
            o['tex_set'] = 'STBY'; o['tex_master'] = e['master']; done.append(n)
        g['stby_uv_applied'] = 'v0.90 2026-10-20 (stby_uv r1, _stby_uv_build 980cb508)'
        R['done'] = len(done); R['ok'] = True
    except Exception:
        R['err'] = traceback.format_exc()[-3000:]; R['ok'] = False
    R['t'] = round(time.time() - R['t0'], 2)
    json.dump(R, open(os.path.join(T, '_stby_uv_apply_result.json'), 'w'), indent=1)
    return None
bpy.app.timers.register(_run, first_interval=0.5)
