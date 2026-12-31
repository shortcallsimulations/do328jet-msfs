# DO328JET - glareshield ear v7.1 rebuild (2026-10-11).  Pipeline rule (_register.py): undo the registration, run the cockpit builders
# that read scene geometry, apply it again.  Steps (one per timer tick, result -> _v71run.json):
#   0 snapshot (per-object world-space geometry signature) + backup copy Model\DO328JET_Exterior_pre_v71.blend
#   1 _register undo + liner_earcut undo (untouched lining: build_mainpanel reads it)   2 build_glare (v7 body + v7.1 ears)   3 build_mainpanel (soffit + GS_UnderLights against the v7 face)
#   4 build_ckptlights (GS_FloodLens_Lit + the other cockpit light fixtures; light_aims for positions.py)   5 _register apply +
#   liner_earcut.py (lining under the ears)
#   6 snapshot again, diff, save   7 renders (optional: RENDER, VIEWS as _earrend.py)
import bpy, json, os, time, traceback, math
SCR = r"C:\dev\do328jet\blender"; OUT = SCR+r"\_v71run.json"
RENDER = globals().get('RENDER', True); TAG = globals().get('TAG', 'e1'); VIEWS = globals().get('VIEWS', [])
SKIP = set(globals().get('SKIP', ())); BACKUP = globals().get('BACKUP', True)
ST = {'step': 0, 'R': {'steps': {}}, 'snap0': None}
def snap():
    S = {}
    dg = bpy.context.evaluated_depsgraph_get()
    for o in bpy.data.objects:
        if o.type != 'MESH': continue
        if not any(c.name.startswith('INT_') for c in o.users_collection): continue
        me = o.data; M = o.matrix_world; n = len(me.vertices)
        if n == 0: S[o.name] = (0, 0, 0, 0); continue
        sx = sy = sz = 0.0
        for v in me.vertices:
            p = M @ v.co; sx += p.x; sy += p.y; sz += p.z
        S[o.name] = (n, round(sx/n, 4), round(sy/n, 4), round(sz/n, 4))
    return S
def run_file(fn, extra=None):
    g = {'__name__': '__main__'}
    if extra: g.update(extra)
    exec(open(SCR+'\\'+fn, encoding='utf-8').read(), g); return g
def _job():
    R = ST['R']; k = ST['step']; t = time.time()
    try:
        if k in SKIP: R['skipped_%d' % k] = True
        elif k == 0:
            ST['snap0'] = snap(); R['n_snap'] = len(ST['snap0'])
            if not BACKUP: raise StopIteration
            p = os.path.join(os.path.dirname(bpy.data.filepath), 'DO328JET_Exterior_pre_v71.blend')
            bpy.ops.wm.save_as_mainfile(filepath=p, copy=True); R['backup'] = p
        elif k == 1:
            g = run_file('_register.py', {'DZ': 0.115, 'MODE': 'undo'}); g['_run'](); R['steps']['undo'] = json.load(open(SCR+r"\_register_result.json"))
            g = run_file('liner_earcut.py', {'MODE': 'undo'}); R['steps']['earcut_undo'] = g.get('result')
        elif k == 2:
            g = run_file('build_glare.py'); R['steps']['glare'] = {'face_mm': g['result']['checks'].get('face_mm'), 'ear': g.get('EAR_INFO')}
        elif k == 3:
            g = run_file('build_mainpanel.py'); r = g.get('result') or {}
            R['steps']['mainpanel'] = {'checks': {kk: r.get('checks', {}).get(kk) for kk in ('soffit', 'clash', 'clashes') if kk in r.get('checks', {})},
                                       'soffit': g.get('SOFFIT_INFO')}
        elif k == 4:
            g = run_file('build_ckptlights.py', {'SAVE': False}); r = g.get('result') or {}
            R['steps']['ckptlights'] = {'made': len(r.get('made', [])), 'warn': r.get('warn'), 'light_aims': r.get('checks', {}).get('light_aims')}
        elif k == 5:
            g = run_file('_register.py', {'DZ': 0.115, 'MODE': 'apply'}); g['_run'](); R['steps']['apply'] = json.load(open(SCR+r"\_register_result.json"))
            g = run_file('liner_earcut.py'); R['steps']['earcut'] = g.get('result')
        elif k == 6:
            s1 = snap(); s0 = ST['snap0']
            R['removed'] = sorted(set(s0)-set(s1)); R['added'] = sorted(set(s1)-set(s0))
            ch = []
            for n in sorted(set(s0) & set(s1)):
                a, b = s0[n], s1[n]
                if a[0] != b[0] or max(abs(a[i]-b[i]) for i in (1, 2, 3)) > 0.0005: ch.append([n, a, b])
            R['changed'] = ch[:80]; R['n_changed'] = len(ch)
            bpy.ops.wm.save_mainfile(); R['saved'] = True
        elif k == 7:
            if not RENDER: R['done'] = True; json.dump(R, open(OUT, 'w'), default=str); return None
            g = {'TAG': TAG, 'PHOTOS': True, 'VIEWS': VIEWS}
            src = open(SCR+r"\_earrend.py", encoding='utf-8').read().replace('bpy.app.timers.register(_go, first_interval=0.3)', '')
            exec(src, g); g['_go'](); R['render'] = json.load(open(SCR+r"\_camrend_result.json"))
            R['done'] = True; json.dump(R, open(OUT, 'w'), default=str); return None
        R['t%d' % k] = round(time.time()-t, 1)
    except StopIteration:
        pass
    except Exception:
        R['err_step'] = k; R['err'] = traceback.format_exc()[-4000:]; json.dump(R, open(OUT, 'w'), default=str); return None
    json.dump(R, open(OUT, 'w'), default=str)
    ST['step'] = k+1; return 0.3
if os.path.exists(OUT): os.remove(OUT)
bpy.app.timers.register(_job, first_interval=0.5)
