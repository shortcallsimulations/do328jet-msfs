import bpy, numpy as np
for n in ('FUS_WinRetainer_L','FUS_WinRetainer_R','INT_EnvOccluder'):
    o=bpy.data.objects[n]; me=o.data; co=np.empty(len(me.vertices)*3); me.vertices.foreach_get('co',co)
    np.save(r"C:\dev\do328jet\blender\tools\ck\cr\\_fp_%s_main_local.npy" % n, co.reshape(-1,3)); np.save(r"C:\dev\do328jet\blender\tools\ck\cr\\_fp_%s_main_mw.npy" % n, np.array(o.matrix_world))
for n in ('FUS_Fuselage','FUS_Barrel'):
    o=bpy.data.objects[n]; me=o.data; co=np.empty(len(me.vertices)*3); me.vertices.foreach_get('co',co)
    np.save(r"C:\dev\do328jet\blender\tools\ck\cr\\_fp_%s_main_local.npy" % n, co.reshape(-1,3)); np.save(r"C:\dev\do328jet\blender\tools\ck\cr\\_fp_%s_main_mw.npy" % n, np.array(o.matrix_world))
