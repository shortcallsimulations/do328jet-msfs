# DO328JET v0.72 wing-detail clearance checks (run in a timer; writes _chk72.json next to the review renders).  The builder
# build_wing_det72.py runs the same checks at the end (R['checks']); this re-runs them without rebuilding.
import bpy, math, json, os, time
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
OUT = r"C:\dev\do328jet\blender\review\wing_v072"; os.makedirs(OUT, exist_ok=True)
PANELS = {'GndIn': 69.6, 'GndOut': 69.6, 'Roll': 68.0}
def _run():
    t0 = time.time(); R = {}
    try:
        sc = bpy.context.scene; vl = bpy.context.view_layer; sc.frame_set(0); vl.update(); dg = bpy.context.evaluated_depsgraph_get()
        def obvh(n, D=None):
            o = bpy.data.objects[n]; oe = o.evaluated_get(dg); me = oe.to_mesh(); M = o.matrix_world if D is None else D @ o.matrix_world
            t = BVHTree.FromPolygons([M @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons]); oe.to_mesh_clear(); return t
        TW = obvh('WING_Main'); R['t_wing'] = round(time.time()-t0, 1)
        for s in ('L', 'R'):
            TF = obvh('WING_Flap_'+s); TS = obvh('WING_SplHingeFix_'+s)
            for pn, deg in PANELS.items():
                o = bpy.data.objects['WING_Spoiler%s_%s' % (pn, s)]
                for th in (0.0, 10.0, 25.0, 45.0, deg):
                    D = o.matrix_world @ Matrix.Rotation(math.radians(th), 4, 'X') @ o.matrix_world.inverted()
                    tp = obvh(o.name, D); k = '%s_%s_%02.0f' % (pn, s, th)
                    R[k+'_wing'] = len(tp.overlap(TW)); R[k+'_flap'] = len(tp.overlap(TF)); R[k+'_arms'] = len(tp.overlap(TS))
                    R[k+'_lugs_arms'] = len(obvh('WING_SplHinge_%s_%s' % (pn, s), D).overlap(TS))
                    if pn != 'Roll':
                        R[k+'_horn_wing'] = len(obvh('WING_SplHorn_%s_%s' % (pn, s), D).overlap(TW))
                    R[k+'_seal_flap'] = len(obvh('WING_SplSeal_%s_%s' % (pn, s), D).overlap(TF))
            R['arms_wing_'+s] = len(TS.overlap(TW))
        for f in (0, 50, 100):
            sc.frame_set(f); vl.update(); dg = bpy.context.evaluated_depsgraph_get()
            for s in ('L', 'R'):
                for pn in ('GndIn', 'GndOut'):
                    R['act_%s_%s_f%03d_rod' % (pn, s, f)] = len(obvh('WING_SplActRod_%s_%s' % (pn, s)).overlap(TW))
                    R['act_%s_%s_f%03d_barrel' % (pn, s, f)] = len(obvh('WING_SplActBarrel_%s_%s' % (pn, s)).overlap(TW))
                    if f == 0:
                        o = bpy.data.objects['WING_Spoiler%s_%s' % (pn, s)]; Mw = o.matrix_world
                        rt = bpy.data.objects['WING_SplActRod_%s_%s' % (pn, s)].matrix_world.translation
                        R['act_%s_%s_eye_local' % (pn, s)] = [round(v, 4) for v in (Mw.inverted() @ rt)]
        sc.frame_set(0); vl.update(); dg = bpy.context.evaluated_depsgraph_get()
        R['light_wing_L'] = len(obvh('LIGHT_WingTip_L').overlap(TW)); R['light_wing_R'] = len(obvh('LIGHT_WingTip_R').overlap(TW))
    except Exception:
        import traceback; R['err'] = traceback.format_exc()[-1500:]
    R['secs'] = round(time.time()-t0, 1)
    json.dump(R, open(os.path.join(OUT, '_chk72.json'), 'w'), indent=0)
    return None
bpy.app.timers.register(_run, first_interval=0.2)
result = {'queued': True}
