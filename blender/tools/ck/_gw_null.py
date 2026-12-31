import bpy
c=bpy.data.collections.get('CKREV_GSWin')
if c:
    for o in list(c.objects): bpy.data.objects.remove(o, do_unlink=True)
result={'notes':['baseline']}
