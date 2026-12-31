# DO328JET v0.88 apply (the author 2026-10-20: "Very very nice. Leave out the ground evac checklist permanently" -> "Go ahead and save and
# deploy"): glareshield gs8 step 1 (12 deg outer sections, items, soffit, floods, panel corners, dark bezels) + step 2 (end pieces,
# bead curl, seal strip) in the LIVE session from a timer.  Patch _gs8_build5.py + ep_L5.json; guard CKPT_Glareshield['gs8'].
# Records the outer flood lens vertices before / after (systems.cfg lightdefs) -> _gs8_apply_result.json.  Does NOT save.
import bpy, json, os, time, traceback
T = r"C:\dev\do328jet\blender\tools\ck\gs8"
ARGS = {'psi': 12.0, 'u_c': 0.22, 'ep': os.path.join(T, 'ep_L5.json')}
def lens(nm):
    o = bpy.data.objects.get(nm)
    if not o: return None
    mw = o.matrix_world; P = [mw @ v.co for v in o.data.vertices]
    return {s: [list(p) for p in P if p.x*s > 0.30] for s in (1, -1)}
def _run():
    R = {'t0': time.time()}
    try:
        gs = bpy.data.objects.get('CKPT_Glareshield')
        if gs is None: R['err'] = 'CKPT_Glareshield missing'
        elif gs.get('gs8'): R['skipped'] = 'already applied: %s' % gs.get('gs8')
        else:
            names0 = sorted(o.name for o in bpy.data.objects)
            R['lens_before'] = {nm: lens(nm) for nm in ('GS_FloodLens_Lit', 'GS_UnderLights')}
            G = {'__name__': '__gs8_apply__', 'ARGS': ARGS}
            src = os.path.join(T, '_gs8_build5.py')
            exec(compile(open(src, encoding='utf-8').read(), src, 'exec'), G)
            R['patch'] = G.get('RESULT')
            R['lens_after'] = {nm: lens(nm) for nm in ('GS_FloodLens_Lit', 'GS_UnderLights')}
            names1 = sorted(o.name for o in bpy.data.objects)
            R['objects_same'] = names0 == names1; R['n_obj'] = len(names1)
            bad = {}
            for nm in ('CKPT_Glareshield', 'CKPT_GS_Soffit', 'CKPT_GSCloseout_L', 'CKPT_GSCloseout_R', 'CKPT_Panel'):
                me = bpy.data.objects[nm].data; bad[nm] = dict(verts=len(me.vertices), faces=len(me.polygons),
                    zero=sum(1 for p in me.polygons if p.area < 1e-10), mats=[m.name if m else None for m in me.materials])
            R['meshes'] = bad
            gs['gs8'] = 'v0.88 2026-10-20 (_gs8_build5 af54dda8, ep_L5 6e98f012)'
            R['ok'] = True
    except Exception:
        R['err'] = traceback.format_exc()[-4000:]
    R['t'] = round(time.time()-R['t0'], 2)
    json.dump(R, open(os.path.join(T, '_gs8_apply_result.json'), 'w'), default=str)
    return None
bpy.app.timers.register(_run, first_interval=0.5)
