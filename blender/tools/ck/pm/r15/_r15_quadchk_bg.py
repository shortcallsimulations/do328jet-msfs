# run blender/_quadchk.py (lever clearance along the clips) on a file in background and dump the result
#   blender -b <file.blend> --factory-startup --python _r15_quadchk_bg.py -- <out.json>
import bpy, sys, json, traceback
OUTP = sys.argv[sys.argv.index('--') + 1]
try:
    bpy.context.scene.frame_set(0); g = {}
    src = open(r"C:\dev\do328jet\blender\_quadchk.py", encoding='utf-8').read()
    m0 = "MINR = {'CKPT_PED_FLAP': 0.1135}"
    if bpy.data.objects['CKPT_PED_LDGEMG'].get('pm_r15'):   # r15+ LDG EMG grip rests flush (0.0945-0.1045 from the pivot): only the stem is ignored
        assert src.count(m0) == 1; src = src.replace(m0, "MINR = {'CKPT_PED_FLAP': 0.1135, 'CKPT_PED_LDGEMG': 0.0935}")
    exec(src, g)
    R = {'ok': True, 'file': bpy.data.filepath, 'result': g['result']}
except Exception:
    R = {'ok': False, 'err': traceback.format_exc()[-2000:]}
json.dump(R, open(OUTP, 'w'), indent=1, default=str)
