import bpy, numpy as np
for n in ('FUS_Fuselage','FUS_Barrel'):
    o=bpy.data.objects[n]; me=o.data; co=np.empty(len(me.vertices)*3); me.vertices.foreach_get('co',co)
    M=np.array(o.matrix_world); W=co.reshape(-1,3)@M[:3,:3].T+M[:3,3]
    np.save(r"C:\dev\do328jet\blender\tools\ck\cr\\_fp_%s_main.npy" % n, W)
