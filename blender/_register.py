# DO328JET - cockpit REGISTRATION step (2026-10-11, trial; the author: "Yes, raise it").  The panel group (main panel, glareshield, pedestal,
# columns / yokes, side-console tops, panel wings, hand mics) is built in the PANEL FRAME of the interior photos; this step registers it to
# the airframe by +DZ in WL.  Evidence (photosolve/gs3, reg/): the visible windshield bottom-outboard corners traced back onto the glass
# plane sit 11.6 / 11.9 / 10.7 cm below the model glass corner with matching BL; windshield top edge 13-17 cm (lining hides a few cm);
# overhead console ~8, compass ~12 cm.  Airframe, floor, liner, reveals, seats, rudder pedals, overhead, compass, EFB mounts stay.
#   SHIFT   objects move rigidly (+DZ on the world matrix; location keyframes on Z shifted too); children follow.
#   STRETCH floor-standing parts: vertices above SPLIT move +DZ, the base stays on the floor (pedestal, side consoles, wing lowers,
#           forward consoles, control columns - the column's floor pitch pivot stays, its child yoke moves +DZ).
# Idempotent: every processed object carries ['reg_dz']; MODE 'apply' (default) brings everything to DZ, 'undo' back to 0.
# PIPELINE RULE: the cockpit builders (14 build_cockpit .. 14k build_handmic, 21 build_ckptlights) build in the panel frame and some
# read other objects' geometry (soffit <- glareshield, handmic <- wing jack, ckptlights <- GS_UnderLights).  Before re-running any of
# them run this with MODE='undo', then the builders, then MODE='apply' (an object rebuilt from registered geometry would otherwise be
# lifted twice).  v0.57 (v7.2 ears): build_glare.py reads the panel / wing top edge and the airframe lining, and DELETES every GS_* object
# (GS_UnderLights from build_mainpanel 1c, GS_FloodLens_Lit from build_ckptlights), and build_mainpanel reads the lining (wing fairing):
# run liner_earcut.py MODE='undo' with this undo, rebuild glare -> mainpanel -> ckptlights, then 'apply' + liner_earcut.py (_v71run.py).
# Run from a bpy.app.timers callback or directly; writes _register_result.json.
import bpy, json, time, traceback
from mathutils import Matrix, Vector
SCR = r"C:\dev\do328jet\blender"; OUT = SCR+r"\_register_result.json"
DZ = globals().get('DZ', 0.115); MODE = globals().get('MODE', 'apply'); SPLIT = 2.07
SHIFT_COLL = ('INT_MainPanel', 'INT_Glareshield', 'INT_Pedestal')
STRETCH = {'CKPT_SideConsole_L', 'CKPT_SideConsole_R', 'CKPT_ConsoleFwd_L', 'CKPT_ConsoleFwd_R', 'CKPT_WingLower_L', 'CKPT_WingLower_R',
           'CKPT_Pedestal', 'CKPT_PedestalTrim', 'CKPT_PedestalAft', 'CKPT_Column_L', 'CKPT_Column_R'}
SHIFT_NAMES = {'CKPT_Glareshield', 'CKPT_WSFrame_L', 'CKPT_WSFrame_R', 'CKPT_WSCap_L', 'CKPT_WSCap_R', 'GS_FloodLens_Lit',
               'CKPT_Tiller', 'CKPT_TillerPlacard', 'CKPT_Tiller_Knob', 'CKPT_StowageLid_L', 'CKPT_StowageLid_R', 'CKPT_Flashlight_L',
               'CKPT_DocBoxDividers_L', 'CKPT_DocBoxDividers_R'} | \
              {'CKPT_%s_%s' % (b, s) for b in ('MicHolder', 'HandMic', 'MicCord') for s in 'LR'}
# v0.59f: the console-light dimmers CKPT_ConsKnob_<s> moved from the console top to the side wall (airframe, TMJ photo) - no longer
# registered; the LH side-wall furnishing (build_lhside.py: stowage unit, cup holder, CB panel, stowage door) is airframe too.
def members():
    S = set()
    for cn in SHIFT_COLL:
        c = bpy.data.collections.get(cn)
        if c:
            for o in c.all_objects: S.add(o.name)
    for n in SHIFT_NAMES:
        if bpy.data.objects.get(n): S.add(n)
    return S
def move(o, d, log):
    o.matrix_world = Matrix.Translation((0, 0, d)) @ o.matrix_world
    ad = o.animation_data
    if ad and ad.action:
        for fc in ad.action.fcurves:
            if fc.data_path == 'location' and fc.array_index == 2:
                for k in fc.keyframe_points: k.co.y += d; k.handle_left.y += d; k.handle_right.y += d
                log.append('keys:'+o.name)
def stretch(o, d):
    me = o.data
    if me.users > 1: o.data = me = me.copy()
    M = o.matrix_world; Mi = M.inverted(); thr = SPLIT if d > 0 else SPLIT-d*0.5      # undo: moved verts sit above SPLIT+DZ
    dl = Mi.to_3x3() @ Vector((0, 0, d)); n = 0
    for v in me.vertices:
        if (M @ v.co).z > thr: v.co += dl; n += 1
    me.update(); return n
def _run():
    out = {'mode': MODE, 'dz': DZ, 'shift': 0, 'stretch': {}, 'skip': 0, 'log': [], 't': 0}; t0 = time.time()
    try:
        S = members() | STRETCH
        for n in sorted(S):
            o = bpy.data.objects.get(n)
            if o is None: continue
            cur = float(o.get('reg_dz', 0.0)); tgt = DZ if MODE == 'apply' else 0.0; d = round(tgt-cur, 6)
            if abs(d) < 1e-9: out['skip'] += 1; continue
            if n in STRETCH:
                if MODE == 'apply' and cur != 0.0: out['log'].append('STRETCH %s already at %.3f - rebuild it first' % (n, cur)); continue
                out['stretch'][n] = stretch(o, d)
                for ch in o.children: move(ch, d, out['log']); ch['reg_dz'] = tgt
            else:
                p = o.parent
                if p is not None and p.name in S and p.name not in STRETCH:
                    o['reg_dz'] = tgt; continue                                   # follows its moved parent
                if p is not None and p.name in STRETCH: o['reg_dz'] = tgt; continue  # moved with the stretched parent's children pass
                move(o, d, out['log']); out['shift'] += 1
            o['reg_dz'] = tgt
            for ch in o.children_recursive: ch['reg_dz'] = tgt
        bpy.context.view_layer.update(); out['ok'] = True
    except Exception:
        out['ok'] = False; out['err'] = traceback.format_exc()[-3000:]
    out['t'] = round(time.time()-t0, 1); json.dump(out, open(OUT, 'w')); return None
