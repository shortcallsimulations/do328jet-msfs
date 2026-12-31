# AVX + STBY textures -> main file, LIVE session from a timer: _tex_assign.assign_all() (md5-checked), guard GS_FGP['avx_stby_tex'].
# Result -> _tex_apply_result.json.  Does NOT save.
import bpy, json, os, time, hashlib, traceback
T = r"C:\dev\do328jet\blender\tools\ck\avx_uv"
def _run():
    R = {'t0': time.time()}
    try:
        g = bpy.data.objects['GS_FGP']
        if g.get('avx_stby_tex'): raise RuntimeError('already applied: %s' % g.get('avx_stby_tex'))
        p = os.path.join(T, '_tex_assign.py'); m = hashlib.md5(open(p, 'rb').read()).hexdigest()
        if m != '77bd6ae6fbd2013d93ed4e0a180d5942': raise RuntimeError('assign md5 %s' % m)
        ns = {'__name__': '__tex_assign__'}; exec(compile(open(p, encoding='utf-8').read(), p, 'exec'), ns)
        R['assign'] = ns['assign_all'](); R['ok'] = all(v['parts'] > 0 and not v['skipped'] and all(v['img']) for v in R['assign'].values())
        if R['ok']: g['avx_stby_tex'] = 'v0.90t 2026-10-20 (_tex_assign %s)' % m[:8]
    except Exception:
        R['err'] = traceback.format_exc()[-3000:]; R['ok'] = False
    R['t'] = round(time.time() - R['t0'], 2)
    json.dump(R, open(os.path.join(T, '_tex_apply_result.json'), 'w'), indent=1)
    return None
bpy.app.timers.register(_run, first_interval=0.5)
