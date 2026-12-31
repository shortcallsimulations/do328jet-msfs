# DO328JET - cockpit check 2026-10-16 (the author: "Go ahead and build with those corrections"): pedestal a little wider through the RMU
# rows and a slimmer light rim, so the RMUs get the dark margin the photos show (UHQ: ~21 mm outboard of each RMU, ours ~16 mm; the
# RMUs themselves match the photos and are not moved).  Pipeline per _register.py: registration undo -> build_pedestal.py with PG_OVR
# -> registration apply.  exec() (timer via _trun.py) with optional DW (m per side), TRIM_R (m), ROWS (rise start, full, fall start,
# zero - handout rows).  Result in PEDW.
import bpy, json, math, time
B = r"C:\dev\do328jet\blender"
# v3 (the author: "v3 and the remaining fixes"): UHQ rim position, both sides averaged (cancels the camera's lateral offset), handout rows
# 315-1840: the v0.75 pedestal is 5.5 +- 0.8 mm/side narrow on EVERY row (RMU rows and quadrant alike) -> DW 0.0055, ROWS None;
# bright rim run photo ~0.9x the 12 mm tube -> TRIM_R 0.0055.
DW = globals().get('DW', 0.006); TRIM_R = globals().get('TRIM_R', 0.0040); ROWS = globals().get('ROWS', (470, 620, 820, 1050))
FLOOR_DW = globals().get('FLOOR_DW', 0.0)
T0 = time.time(); R = {'DW': DW, 'TRIM_R': TRIM_R, 'ROWS': ROWS, 'FLOOR_DW': FLOOR_DW}
def _ss(a, b, x):
    t = max(0.0, min(1.0, (x-a)/(b-a))); return t*t*(3.0-2.0*t)
def base_hw(y):
    """handout outline: 0.225 to row 470, straight taper to 0.152 at row 1250"""
    return 0.225 if y <= 470 else (0.152 if y >= 1250 else 0.225+(0.152-0.225)*(y-470)/(1250-470))
def half_width(y):
    """handout outline + DW eased in over the RMU rows and back out below them;
    ROWS = None: + DW on every row (v3 - the UHQ photo shows the whole pedestal ~5.5 mm/side wider than the handout, taper unchanged)"""
    base = base_hw(y)
    if ROWS is None: return base+DW
    return base+DW*_ss(ROWS[0], ROWS[1], y)*(1.0-_ss(ROWS[2], ROWS[3], y))
def reg(mode):
    g = {'__name__': '__reg__', 'MODE': mode}; exec(open(B+r"\_register.py", encoding='utf-8').read(), g); g['_run']()
    r = json.load(open(B+r"\_register_result.json")); return {k: r.get(k) for k in ('ok', 'shift', 'skip', 'err')} | {'n_stretch': len(r.get('stretch', {}))}
R['undo'] = reg('undo')
if R['undo'].get('ok'):
    try:
        g = {'__name__': '__ped__', 'PG_OVR': {'half_width': half_width, 'TRIM_R': TRIM_R}}
        src = open(B+r"\build_pedestal.py", encoding='utf-8').read()
        # build_pedestal.py ends with bpy.ops.wm.save_mainfile() - here that would save the main .blend mid-pipeline (registration
        # undone) without the author's OK (it did on 2026-10-16 09:48).  Strip it; saving is a separate, approved step.
        assert src.count("bpy.ops.wm.save_mainfile()") == 1
        src = src.replace("bpy.ops.wm.save_mainfile()", "pass  # ped_widen: no save")
        # v3: the floor footprint keeps the handout width (FLOOR_DW, default 0) - the floor channels under the inboard pedals start
        # 1 mm outboard of it (CKPT_PedalChannel_L2/R2, |BL| 0.226); the side walls lean in by DW over their height (< 1 deg)
        k1 = "rings.append([(hw, P.y, P.z), (-hw, P.y, P.z), (-hw, P.y, PG['FLOOR']), (hw, P.y, PG['FLOOR'])])"
        k2 = "hw0 = PG['half_width'](Y_TOP)"
        assert src.count(k1) == 1 and src.count(k2) == 1
        src = src.replace(k1, "hf = PG['half_width_floor'](Y_TOP+s*HPX); rings.append([(hw, P.y, P.z), (-hw, P.y, P.z), (-hf, P.y, PG['FLOOR']), (hf, P.y, PG['FLOOR'])])")
        src = src.replace(k2, "hw0 = PG['half_width_floor'](Y_TOP)")
        g['PG_OVR']['half_width_floor'] = lambda y: base_hw(y)+FLOOR_DW
        exec(src, g); r = g.get('result', {})
        R['ped'] = {k: r[k] for k in list(r)[:12] if not isinstance(r[k], (list, dict)) or len(str(r[k])) < 300}
    except Exception:
        import traceback; R['ped_error'] = traceback.format_exc()[-2500:]
    R['apply'] = reg('apply')
R['t'] = round(time.time()-T0, 1)
PEDW = R
