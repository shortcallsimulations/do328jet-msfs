# experiment: review copies of CKPT_Liner / CKPT_Reveal_SideWin_L without the crumpled post-foot faces (LH only) - what is behind them?
import bpy, bmesh
PFX = 'SW1_'
coll = bpy.data.collections.get('CKREV_PF') or bpy.data.collections.new('CKREV_PF')
if coll.name not in [c.name for c in bpy.context.scene.collection.children]: bpy.context.scene.collection.children.link(coll)
for o in list(coll.objects):
    me = o.data; bpy.data.objects.remove(o, do_unlink=True)
    if me and me.users == 0: bpy.data.meshes.remove(me)
DEL = {'CKPT_Liner': globals().get('LINER_DEL', [20659, 20660, 20661, 20662, 20663, 20664]),
       'CKPT_Reveal_SideWin_L': globals().get('REV_DEL', [0, 1, 2, 3, 4, 5])}
notes = []
for name, ids in DEL.items():
    src = bpy.data.objects[name]; c = src.copy(); c.data = src.data.copy(); c.name = PFX + name; c.data.name = PFX + name
    coll.objects.link(c); c['review_of'] = name
    bm = bmesh.new(); bm.from_mesh(c.data); bm.faces.ensure_lookup_table()
    kill = [bm.faces[i] for i in ids if i < len(bm.faces)]
    bmesh.ops.delete(bm, geom=kill, context='FACES_ONLY'); bm.to_mesh(c.data); bm.free(); c.data.update()
    c.hide_render = True; c.hide_viewport = True
    notes.append('%s: %d faces removed' % (name, len(kill)))
result = {'notes': notes}
