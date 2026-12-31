# DO328JET v0.86 apply (the author 2026-10-19: 'Ok to apply and install they are perfect'): _du_tex_assign in the LIVE session from a timer;
# guard CKPT_DU_MFD_L_Bezel['du_tex']; result -> _du_tex_apply_result.json.  No os.remove / no sleeps.
import bpy, json, os, time, traceback
T = r"C:\dev\do328jet\blender\tools\ck\du_uv"
def _run():
    R = {'t0': time.time()}
    try:
        o = bpy.data.objects.get('CKPT_DU_MFD_L_Bezel')
        if o is None: R['err'] = 'CKPT_DU_MFD_L_Bezel missing'
        elif o.get('du_tex'): R['skipped'] = 'already applied'
        else:
            G = {'__name__': 'du_tex_assign'}; exec(compile(open(os.path.join(T, '_du_tex_assign.py'), encoding='utf-8').read(), '_du_tex_assign.py', 'exec'), G)
            R.update(G['assign']()); R['ok'] = True
            m = bpy.data.materials['M_DU_Bezel_TX']
            R['mat'] = {k: m[k] for k in ('tex_base', 'tex_orm', 'tex_rough')}
            R['images'] = [(i.name, i.filepath, tuple(i.size)) for i in bpy.data.images if i.name.startswith('DO328_DU_BEZEL')]
    except Exception:
        R['err'] = traceback.format_exc()[-3000:]
    R['t'] = round(time.time() - R['t0'], 1)
    json.dump(R, open(os.path.join(T, '_du_tex_apply_result.json'), 'w'), default=str)
    return None
bpy.app.timers.register(_run, first_interval=0.5)
