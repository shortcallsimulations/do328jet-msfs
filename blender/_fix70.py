# DO328JET v0.70 - copy of _fix69c.py (result -> _fix70.json); EAR61 = False skips _ear61 (glareshield v7.6: the lining is pressed behind
# the new shelf by _shelf70.py, _ear61's pushes made spikes at the bead).
# DO328JET - v0.69c TRIAL chain (2026-10-14, the author's LH glareshield-end photo): only the steps that rebuild the glareshield ears
# (glare_v7 v7.5) and the main panel (WING_ITEMS: placards / vent moved) + ckptlights inside the register undo / apply, then bevel,
# _ear61 / _reveal61 and hygiene; liner_earcut NOT run (the lining's later edits - doc alcove v0.66 - are not in its source).  The other cockpit builders are skipped (unchanged).  SAVE / BACKUP False (comparison run).
# DO328JET - v0.64 chain (2026-10-13, the author's OXY / ECS + ELECTRIC close-ups): _fix63.py + step 4.8 build_overhead.py v0.64 (D-DIN
# lettering 4.0 / 4.5 mm with the label fitter, dead-front legends, broken switch-light outlines, smaller housings, ECS frame + ATS
# labels, ELECTRIC text, guards, TEMP SEL arcs).  The overhead is airframe (not registered); it runs before build_ckptlights (step 5),
# which re-makes OH_PEDFLOOD_PED_FLOOD_LAMP_Lens_Lit.  SAVE / BACKUP default False (comparison runs); result -> _fix64.json.
# DO328JET - v0.63 chain (2026-10-13, the author's cabin-door photo): _fix61.py + floor_raise v0.63 (TWO floor levels: forward 2.115 over the
# nose-gear bay up to STA 3.805, aft 2.000 to the entrance riser; floor-standing bottoms extended; seats / tracks / side platforms on
# the aft level), step 6.58 _step63.py (step box removed - one step from the passage), build_pedestal pocket on the aft level.
# SAVE / BACKUP default False (comparison runs); result -> _fix63.json.
# DO328JET - v0.61 chain (2026-10-13, the author's v0.60 sim test): _fix60b.py + step 6.7 _boot61.py (the column's floating boot flange
# removed).  Code changes picked up by the existing steps: glare_v7 v7.4 (ears keep 6 mm normal clearance from the lining - no shards at
# the glareshield ends), build_mainpanel v3.9 (wing fairing ends 6 mm short of the lining), build_pedals v3.8 (pedal arms + travel / brake
# clips, channels end at the boot's aft edge; v3.9 footwell wall straight back to the console), build_lhside v1.2 (console inner face
# BL 0.688 = the footwell wall plane, the AIRFLOW face flush - mainpanel_geom), build_lhpanel v2 run for both sides + _rhmirror.py (F/O
# side = the captain's side mirrored, no tiller / document door - step 4.56 replaces build_rhwall), build_handmic (RH panel),
# build_ckptlights (RH console light mirrored), 4.57 build_ceilpad (padded ceiling + sun-visor rails), 6.55 _ear61 (ears in front of the
# lining) + _reveal61 (window reveals end 4 mm short of the exterior glass / skin), build_pedals v3.9 filler above the footwell wall.
# SAVE / BACKUP default False (comparison runs); result -> _fix61.json.
# DO328JET - v0.60b chain (2026-10-12): _fix60run.py + build_mainpanel v3.8 (wings fitted to the lining where they sit) and liner_earcut
# v0.60 flags (EARCUT = dict(WING_CUT=..., EAR_LEGACY=..., EAR_PRESS=...)); SAVE / BACKUP default False (comparison runs).
# Step 0.5: liner_relief.py (lining moved out to 15 mm inside the skin at the panel / footwell; once, idempotent).
# Step 6.6 (v0.60 release): floor_raise.py (idempotent) + build_pedals.py v3.7 (pedals, housing, floor channels, footwell wall) - airframe.
# Was: v0.60 sim-test fix chain (2026-10-12; the author's v0.59 sim test, items in the plan doc / task #451).  Same pipeline as
# _tex1run.py (register undo -> cockpit builders -> register apply + liner_earcut -> bevel -> hygiene -> save) with:
#   3    build_ear_placard NOT run - the GROUND EVACUATION placards CKPT_GSEarPlacard_L / _R are deleted (the author: 'remove flashlight and
#        ground evacuation placard from both sides')
#   4    build_mainpanel v3.7: wing handle recess gone, SPEED LIMITATIONS backing plate over the panel / wing joint
#   4.55 build_lhside v1.1: no flashlight
#   4.7  build_pedestal v4.4 (panel frame, like the other registered builders): AV-850A knob sweep 9 -> 3 o'clock, MIC lamp lit twins
# Steps (one per timer tick, result -> _fix60run.json); backup Model\DO328JET_Exterior_pre_v060.blend first.
import bpy, json, os, time, traceback
SCR = r"C:\dev\do328jet\blender"; OUT = SCR+r"\_fix70.json"
SKIP = set(globals().get('SKIP', (0.5, 1.5, 3, 4.45, 4.5, 4.55, 4.56, 4.57, 4.6, 4.7, 4.8, 6.58, 6.6, 6.7))); BACKUP = globals().get('BACKUP', False); SAVE = globals().get('SAVE', False); EARCUT = dict(globals().get('EARCUT', {}))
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
                p = os.path.join(os.path.dirname(bpy.data.filepath), 'DO328JET_Exterior_pre_v069c.blend')
                bpy.ops.wm.save_as_mainfile(filepath=p, copy=True); R['backup'] = p
        elif k == 0.5:
            g = run_file('liner_relief.py'); R['steps']['liner_relief'] = g.get('result')        # v0.60: once (idempotent), before the undo below
        elif k == 1:
            g = run_file('_register.py', {'DZ': 0.115, 'MODE': 'undo'}); g['_run'](); R['steps']['undo'] = json.load(open(SCR+r"\_register_result.json"))
            R['steps']['earcut_undo'] = 'skipped (v0.69c: the lining is kept as it is)'
        elif k == 1.5:
            g = run_file('build_docdoor2.py', {'OPEN_DEG': globals().get('OPEN_DEG', 58.0)}); R['steps']['docdoor2'] = g.get('DOCDOOR2')
        elif k == 2:
            g = run_file('build_glare.py', strip='bpy.ops.wm.save_mainfile()'); R['steps']['glare'] = {'face_mm': g['result']['checks'].get('face_mm')}
        elif k == 3:
            gone = []
            for n in ('CKPT_GSEarPlacard_L', 'CKPT_GSEarPlacard_R'):
                o = bpy.data.objects.get(n)
                if o:
                    me = o.data; bpy.data.objects.remove(o, do_unlink=True); gone.append(n)
                    if me and me.users == 0: bpy.data.meshes.remove(me)
            R['steps']['ear_placard_deleted'] = gone
        elif k == 4:
            g = run_file('build_mainpanel.py', strip='bpy.ops.wm.save_mainfile()'); r = g.get('result') or {}
            R['steps']['mainpanel'] = {'made': len(r.get('made', [])) if isinstance(r.get('made'), list) else None,
                                       'new': [n for n in ('CKPT_FuelUnits_LBS', 'CKPT_FuelUnits_KG', 'CKPT_RadioCallReg_L', 'CKPT_RadioCallReg_R')
                                               if bpy.data.objects.get(n)]}
        elif k == 4.45:
            g = run_file('build_lhpanel.py', {'SIDE': 'L'}); R['steps']['lhpanel'] = g.get('LHPANEL')
            g = run_file('build_lhpanel.py', {'SIDE': 'R'}); R['steps']['rhpanel'] = g.get('LHPANEL')     # v0.61: F/O wall panel (no alcove)
        elif k == 4.5:
            g = run_file('build_handmic.py', strip='bpy.ops.wm.save_mainfile()'); R['steps']['handmic'] = {'made': [n for n in (
                'CKPT_HandMic_L', 'CKPT_HandMic_R', 'CKPT_MicCord_L', 'CKPT_MicCord_R') if bpy.data.objects.get(n)]}
        elif k == 4.55:
            g = run_file('build_lhside.py'); R['steps']['lhside'] = g.get('LHSIDE')
        elif k == 4.56:
            g = run_file('_rhmirror.py'); R['steps']['rhmirror'] = g.get('RHMIRROR')                       # v0.61: F/O side = LH mirrored
            # (build_rhwall.py v0.59j raised panel no longer run - its place is the mirrored stowage door)
        elif k == 4.57:                                                # v0.61: padded ceiling panels + sun-visor rails (airframe; before
            g = run_file('build_ceilpad.py'); R['steps']['ceilpad'] = g.get('CEILPAD')    # ckptlights puts the reading lights on them)
        elif k == 4.6:
            g = run_file('build_tiller.py'); R['steps']['tiller'] = g.get('TILLER')
        elif k == 4.7:
            g = run_file('build_pedestal.py', strip='bpy.ops.wm.save_mainfile()'); r = g.get('result')
            R['steps']['pedestal'] = r if isinstance(r, (dict, list, str)) else str(type(r))
            R['steps']['pedestal_lit'] = sorted(o.name for o in bpy.data.objects if o.name.startswith('CKPT_PED_AUDIO_') and o.name.endswith('_Lit'))
        elif k == 4.8:                                                 # v0.64: overhead rebuilt (airframe, after the pedestal)
            g = run_file('build_overhead.py', {'SAVE': False}); r_ = g.get('result') or {}; c_ = r_.get('checks', {})
            R['steps']['overhead'] = {k_: c_.get(k_) for k_ in ('n_objects', 'font', 'dead_legends', 'label_clash', 'vs_cockpit', 'ctl_clash', 'label_fit')}
        elif k == 5:
            g = run_file('build_ckptlights.py', {'SAVE': False}); r = g.get('result') or {}
            R['steps']['ckptlights'] = {'made': len(r.get('made', [])), 'warn': r.get('warn')}
        elif k == 6:
            g = run_file('_register.py', {'DZ': 0.115, 'MODE': 'apply'}); g['_run'](); R['steps']['apply'] = json.load(open(SCR+r"\_register_result.json"))
            R['steps']['earcut'] = 'skipped (v0.69c)'
        elif k == 6.5:
            g = run_file('_bevel_shell.py'); R['steps']['bevel'] = g.get('BEVEL')
        elif k == 6.55:                                                # v0.61: ears in front of the lining, reveals short of the glass
            if globals().get('EAR61', True): g = run_file('_ear61.py'); R['steps']['ear61'] = g.get('EAR61')
            else: R['steps']['ear61'] = 'skipped (v0.70: glareshield v7.6 shelf - the lining is pressed behind it by _shelf70.py)'
            g = run_file('_reveal61.py'); R['steps']['reveal61'] = g.get('REVEAL61')
        elif k == 6.58:                                                # v0.63: step box removed
            g = run_file('_step63.py'); R['steps']['step63'] = g.get('STEP63')
        elif k == 6.6:                                                 # v0.60 airframe steps (the author OK 2026-10-13): one-height floor, pedals
            g = run_file('floor_raise.py'); R['steps']['floor_raise'] = g.get('result')       # idempotent (floor_dz tags)
            g = run_file('build_pedals.py'); r_ = g.get('result') or {}
            R['steps']['pedals'] = {'made': len(r_.get('made', [])), 'xc': r_.get('xc'), 'fw_x': r_.get('fw_x')}
        elif k == 6.7:                                                 # v0.61: floating boot flange off the columns (idempotent)
            g = run_file('_boot61.py'); R['steps']['boot61'] = g.get('result')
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
            if SAVE: bpy.ops.wm.save_mainfile()
            R['saved'] = SAVE; R['done'] = True
            json.dump(R, open(OUT, 'w'), default=str); return None
        R['t%s' % k] = round(time.time()-t, 1)
    except Exception:
        R['err_step'] = k; R['err'] = traceback.format_exc()[-4000:]; json.dump(R, open(OUT, 'w'), default=str); return None
    json.dump(R, open(OUT, 'w'), default=str)
    SEQ = [0, 0.5, 1, 1.5, 2, 3, 4, 4.45, 4.5, 4.55, 4.56, 4.57, 4.6, 4.7, 4.8, 5, 6, 6.5, 6.55, 6.58, 6.6, 6.7, 7, 8]
    ST['step'] = SEQ[SEQ.index(k)+1]; return 0.3
open(OUT, 'w').write('{}')
bpy.app.timers.register(_job, first_interval=0.5)
