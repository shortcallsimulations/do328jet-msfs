import bpy, json, sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree
OUT = sys.argv[sys.argv.index('--') + 1]; dg = bpy.context.evaluated_depsgraph_get(); O = bpy.data.objects
def xhit(name, y, z):
    o = O[name]; bvh = BVHTree.FromObject(o, dg); M = o.matrix_world; Mi = M.inverted()
    h = bvh.ray_cast(Mi @ Vector((0.6, y, z)), (Mi.to_3x3() @ Vector((1, 0, 0))).normalized(), 1.0)
    return None if h[0] is None else round((M @ h[0]).x, 5)
R = {'frame': bpy.context.scene.frame_current, 'hatch_mw_t': list(O['HATCH_TypeIII_L'].matrix_world.translation), 'ip_mw_t': list(O['HATCH_TypeIII_L_InnerPanel'].matrix_world.translation)}
for z in (2.4, 2.7, 2.93, 3.0, 3.07):
    R['z%.2f' % z] = dict(inner=xhit('HATCH_TypeIII_L_InnerPanel', 11.74, z), side9=xhit('CAB_SidewallPanels_L', 9.0, z), side13=xhit('CAB_SidewallPanels_L', 13.2, z))
o = O['CAB_ExitPlacard_L']; R['placard'] = [[round(c, 5) for c in (o.matrix_world @ v.co)] for v in o.data.vertices]
json.dump(R, open(OUT, 'w'), indent=1); print('B3CHK2')
