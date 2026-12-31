# DO328JET - texture plan phase 1 rebuild (2026-10-11; the author: A ear placards, B cabin-pressure / RADIO CALL placards, E FGP push centres,
# hygiene clean-up - 'everything else I agree with').  Pipeline rule (_register.py): undo the registration, run the cockpit builders,
# apply it again; then the hygiene clean-up as the LAST step (texture plan: freeze after sign-off; idempotent).
# Steps (one per timer tick, result -> _tex1run.json):
#   0 snapshot + backup Model\DO328JET_Exterior_pre_tex1.blend     1 _register undo + liner_earcut undo
#   2 build_glare (v6.1 push centres)   3 build_ear_placard (GROUND EVACUATION, panel frame)   4 build_mainpanel (v3.6 placards)
#   4b build_handmic (the cord ends at the mic-bay jack, which moves with the bay; its own save is skipped)   4c build_tiller (v4)
#   5 build_ckptlights   6 _register apply + liner_earcut (v0.59: + wing cut, finding J)   6b _bevel_shell (item H, rounded shell edges as modifiers)
#   7 _hygiene MODE apply (pilot set)   8 snapshot diff + save
#   v0.59f: 1.5 build_docdoor2 (hatch STA 3.63, round door, alcove; airframe, needs the lining UNDONE)   4.55 build_lhside (LH console + wall)
#   v0.59g: 4.45 build_lhpanel (LH wall panel 40 mm inboard; after 1.5, before the builders that put items on it: 4.5, 4.55, 5)
#   v0.59j: 4.56 build_rhwall (RH raised panel forward of the hand mic)
import bpy, json, os, time, traceback
SCR = r"C:\dev\do328jet\blender"; OUT = SCR+r"\_tex1run.json"
SKIP = set(globals().get('SKIP', ())); BACKUP = globals().get('BACKUP', True)
ST = {'step': 0, 'R': {'steps': {}}, 'snap0': None}
def snap():
    S = {}
    for o in bpy.data.objects:
        if o.type != 'MESH' or not any(c.name.startswith('INT_') for c in o.users_collection): continue
        me = o.data; M = o.matrix_world; n = len(me.vertices)
        if n == 0: S[o.name] = (0, 0, 0, 0); continue
        sx = sy = sz = 0.0
        for v in me.vertices:
            p = M @ v.co; sx += p.x; sy += p.y; sz += p.z
        S[o.name] = (n, round(sx/n, 4), round(sy/n, 4), round(sz/n, 4))
    return S
def run_file(fn, extra=None, strip=None):
    g = {'__name__': '__main__'}
    if extra: g.update(extra)
    src = open(SCR+'\\'+fn, encoding='utf-8').read()
    if strip: src = src.replace(strip, '')
    exec(src, g); return g
def _job():
    R = ST['R']; k = ST['step']; t = time.time()
    try:
        if k in SKIP: R['skipped_%d' % k] = True
        elif k == 0:
            ST['snap0'] = snap(); R['n_snap'] = len(ST['snap0'])
            if BACKUP:
                p = os.path.join(os.path.dirname(bpy.data.filepath), 'DO328JET_Exterior_pre_tex1.blend')
                bpy.ops.wm.save_as_mainfile(filepath=p, copy=True); R['backup'] = p
        elif k == 1:
            g = run_file('_register.py', {'DZ': 0.115, 'MODE': 'undo'}); g['_run'](); R['steps']['undo'] = json.load(open(SCR+r"\_register_result.json"))
            g = run_file('liner_earcut.py', {'MODE': 'undo'}); R['steps']['earcut_undo'] = g.get('result')
        elif k == 1.5:
            g = run_file('build_docdoor2.py', {'OPEN_DEG': globals().get('OPEN_DEG', 58.0)}); R['steps']['docdoor2'] = g.get('DOCDOOR2')
        elif k == 2:
            g = run_file('build_glare.py'); R['steps']['glare'] = {'face_mm': g['result']['checks'].get('face_mm')}
        elif k == 3:
            g = run_file('build_ear_placard.py'); R['steps']['ear_placard'] = g.get('EAR_PLACARD')
        elif k == 4:
            g = run_file('build_mainpanel.py'); r = g.get('result') or {}
            R['steps']['mainpanel'] = {'made': len(r.get('made', [])) if isinstance(r.get('made'), list) else None,
                                       'new': [n for n in ('CKPT_FuelUnits_LBS', 'CKPT_FuelUnits_KG', 'CKPT_RadioCallReg_L', 'CKPT_RadioCallReg_R')
                                               if bpy.data.objects.get(n)]}
        elif k == 4.45:
            g = run_file('build_lhpanel.py'); R['steps']['lhpanel'] = g.get('LHPANEL')
        elif k == 4.5:
            g = run_file('build_handmic.py', strip='bpy.ops.wm.save_mainfile()'); R['steps']['handmic'] = {'made': [n for n in (
                'CKPT_HandMic_L', 'CKPT_HandMic_R', 'CKPT_MicCord_L', 'CKPT_MicCord_R') if bpy.data.objects.get(n)]}
        elif k == 4.55:
            g = run_file('build_lhside.py'); R['steps']['lhside'] = g.get('LHSIDE')
        elif k == 4.56:
            g = run_file('build_rhwall.py'); R['steps']['rhwall'] = g.get('RHWALL')
        elif k == 4.6:
            g = run_file('build_tiller.py'); R['steps']['tiller'] = g.get('TILLER')
        elif k == 5:
            g = run_file('build_ckptlights.py', {'SAVE': False}); r = g.get('result') or {}
            R['steps']['ckptlights'] = {'made': len(r.get('made', [])), 'warn': r.get('warn')}
        elif k == 6:
            g = run_file('_register.py', {'DZ': 0.115, 'MODE': 'apply'}); g['_run'](); R['steps']['apply'] = json.load(open(SCR+r"\_register_result.json"))
            g = run_file('liner_earcut.py'); R['steps']['earcut'] = g.get('result')
        elif k == 6.5:
            g = run_file('_bevel_shell.py'); R['steps']['bevel'] = g.get('BEVEL')
        elif k == 7:
            g = run_file('_hygiene.py', {'MODE': 'apply'}, strip='bpy.app.timers.register(_run, first_interval=0.3)'); g['_run']()
            h = json.load(open(SCR+r"\_hygiene.json")); R['steps']['hygiene'] = {'err': h.get('err'), 'checked': h.get('checked'),
                                                                                 'changed': {n: [d['dup_deleted'], d['before']['loose']-d['after']['loose'],
                                                                                                 d['before']['zero']-d['after']['zero'], d['max_move_mm']]
                                                                                             for n, d in h['objects'].items()}}
        elif k == 8:
            s1 = snap(); s0 = ST['snap0']
            R['removed'] = sorted(set(s0)-set(s1)); R['added'] = sorted(set(s1)-set(s0))
            ch = []
            for n in sorted(set(s0) & set(s1)):
                a, b = s0[n], s1[n]
                if a[0] != b[0] or max(abs(a[i]-b[i]) for i in (1, 2, 3)) > 0.0005: ch.append([n, a, b])
            R['changed'] = ch[:120]; R['n_changed'] = len(ch)
            bpy.ops.wm.save_mainfile(); R['saved'] = True; R['done'] = True
            json.dump(R, open(OUT, 'w'), default=str); return None
        R['t%s' % k] = round(time.time()-t, 1)
    except Exception:
        R['err_step'] = k; R['err'] = traceback.format_exc()[-4000:]; json.dump(R, open(OUT, 'w'), default=str); return None
    json.dump(R, open(OUT, 'w'), default=str)
    SEQ = [0, 1, 1.5, 2, 3, 4, 4.45, 4.5, 4.55, 4.56, 4.6, 5, 6, 6.5, 7, 8]
    ST['step'] = SEQ[SEQ.index(k)+1]; return 0.3
if os.path.exists(OUT): os.remove(OUT)
bpy.app.timers.register(_job, first_interval=0.5)
