import bpy
for cn in ('CKREV_GSWin','CKREV_GSFace'):
    c=bpy.data.collections.get(cn)
    if c:
        for o in list(c.objects):
            me=o.data if o.type=='MESH' else None
            bpy.data.objects.remove(o, do_unlink=True)
            if me is not None and me.users==0: bpy.data.meshes.remove(me)
result={'notes':['baseline (review copies removed)']}
