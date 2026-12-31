# DO328JET v0.84 apply (the author 2026-10-19: 'Go ahead'): runs the approved review build _v084n_build_r3.py in the LIVE session from a timer,
# without its save (the main file is saved separately, after a backup), log -> _v084_apply.json, result -> _v084_apply_result.json.
# Removes the scratch scene the booleans used; guard OH_ICEFUEL_Panel['v084_applied'].  No os.remove / no sleeps.
import bpy, json, os, time, traceback
T = r"C:\dev\do328jet\blender\tools\ck\v084n"
OUTJ = os.path.join(T, '_v084_apply_result.json')
def _run():
    R = {'t0': time.time()}
    try:
        o = bpy.data.objects.get('OH_ICEFUEL_Panel')
        if o is None: R['err'] = 'OH_ICEFUEL_Panel missing'
        elif o.get('v084_applied'): R['skipped'] = 'already applied'
        else:
            src = open(os.path.join(T, '_v084n_build_r3.py'), encoding='utf-8').read()
            assert src.count('bpy.ops.wm.save_mainfile()') == 1 and src.count("'_v084n_build.json'") == 1
            src = src.replace('bpy.ops.wm.save_mainfile()', 'pass  # v0.84 apply: saved separately')
            src = src.replace("'_v084n_build.json'", "'_v084_apply.json'")
            g = {'__name__': '__main__'}
            exec(compile(src, '_v084n_build_r3.py', 'exec'), g)
            scr = bpy.data.scenes.get('V084N_SCRATCH')
            if scr is not None: bpy.data.scenes.remove(scr)
            o['v084_applied'] = 1
            L = g['LOG']
            R.update({'ok': True, 'n': L['n_fasteners'], 'errors': L['errors'], 'how': L.get('how'), 'toconf': L.get('toconf'),
                      'arrows': L.get('arrows'), 'paint': {k: v['flipped_to_crew'] for k, v in L['paint'].items()},
                      'scenes': [s.name for s in bpy.data.scenes], 'dirty': bpy.data.is_dirty})
    except Exception:
        R['err'] = traceback.format_exc()[-3000:]
    R['t'] = round(time.time() - R['t0'], 1)
    json.dump(R, open(OUTJ, 'w'), default=str)
    return None
bpy.app.timers.register(_run, first_interval=0.5)
