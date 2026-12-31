# DO328JET v0.87 apply (the author 2026-10-19: "You can apply now, yes make them light"): FGP v7 rebuilt in the LIVE session from a timer
# (_fgp7_build.py with the repo fgp_v7.py) + light unlit mode bars (M_FGP_Bar); guard GS_FGP['fgp_v7']; result _fgp7_apply_result.json.
import bpy, json, os, time, traceback
T = r"C:\dev\do328jet\blender\tools\ck\fgp7"
def _run():
    R = {'t0': time.time()}
    try:
        o = bpy.data.objects.get('GS_FGP')
        if o is None: R['err'] = 'GS_FGP missing'
        elif o.get('fgp_v7'): R['skipped'] = 'already applied'
        else:
            G = {'__name__': '__fgp7_apply__', 'ARGS': {'fgp_src': r"C:\dev\do328jet\blender\fgp_v7.py"}}
            exec(compile(open(os.path.join(T, '_fgp7_build.py'), encoding='utf-8').read(), '_fgp7_build.py', 'exec'), G)
            R['build'] = G['RESULT']
            m = bpy.data.materials['M_FGP_Bar']; col = (0.62, 0.63, 0.61, 1.0)
            m.diffuse_color = col
            if m.use_nodes and m.node_tree:
                for n in m.node_tree.nodes:
                    if n.type == 'BSDF_PRINCIPLED': n.inputs['Base Color'].default_value = col
            bpy.data.objects['GS_FGP']['fgp_v7'] = 1
            R['ok'] = True
    except Exception:
        R['err'] = traceback.format_exc()[-3000:]
    R['t'] = round(time.time() - R['t0'], 2)
    json.dump(R, open(os.path.join(T, '_fgp7_apply_result.json'), 'w'), default=str)
    return None
bpy.app.timers.register(_run, first_interval=0.5)
