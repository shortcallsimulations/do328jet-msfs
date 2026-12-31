# DO328JET v0.85s apply (the author 2026-10-19 on the v0.85s sheets: 'apply and deploy'): runs the approved _v085s_build.py r2 in the LIVE
# session from a timer (its save line disabled - saved separately after the backup DO328JET_Exterior_pre_v085s.blend); guard
# CKPT_Seat_L['v085s_dx']; checks -> _v085s_apply_main.json, result -> _v085s_apply_result.json.  No os.remove / no sleeps.
import bpy, json, os, time, traceback
T = r"C:\dev\do328jet\blender\tools\ck\v085s"
OUTJ = os.path.join(T, '_v085s_apply_result.json')
def _run():
    R = {'t0': time.time()}
    try:
        s = bpy.data.objects.get('CKPT_Seat_L')
        if s is None: R['err'] = 'CKPT_Seat_L missing'
        elif 'v085s_dx' in s.keys(): R['skipped'] = 'already applied'
        else:
            src = open(os.path.join(T, '_v085s_build.py'), encoding='utf-8').read()
            assert src.count('bpy.ops.wm.save_mainfile()') == 1 and src.count("'_v085s_build.json'") == 1
            src = src.replace('bpy.ops.wm.save_mainfile()', 'pass').replace("'_v085s_build.json'", "'_v085s_apply_main.json'")
            exec(compile(src, '_v085s_build.py', 'exec'), {'__name__': '__main__'})
            D = bpy.data
            R.update({'ok': True, 'dirty': D.is_dirty,
                      'seats': {o.name: [round(o.location.x, 4), o.get('v085s_dx')] for o in D.objects if o.get('tag') == 'crewseat_v3'},
                      'boots': {n: round(D.objects[n].location.x, 4) for n in ('CKPT_ColumnBoot_L', 'CKPT_ColumnBoot_R')},
                      'click': {n: [D.objects[n].parent.name, len(D.objects[n].data.vertices), [m.name for m in D.objects[n].data.materials]]
                                for n in ('CKPT_PED_PWR_L_Click', 'CKPT_PED_PWR_R_Click') if n in D.objects},
                      'levers_rot': {s_: round(D.objects['CKPT_PED_PWR_' + s_].rotation_euler.x, 6) for s_ in 'LR'}})
    except Exception:
        R['err'] = traceback.format_exc()[-3000:]
    R['t'] = round(time.time() - R['t0'], 1)
    json.dump(R, open(OUTJ, 'w'), default=str)
    return None
bpy.app.timers.register(_run, first_interval=0.5)
