# r18 review: freeze the keyed visor actions at one clip frame, then render with _pm_rend_bg.py (which resets the scene to frame 0)
#   blender -b <file.blend> --factory-startup --python _r18_pose_rend.py -- <args.json> <frame>
import bpy, sys
a = sys.argv[sys.argv.index('--') + 1:]; FR = int(a[1])
sc = bpy.context.scene; sc.frame_set(FR); bpy.context.view_layer.update()
anim = [o for o in bpy.data.objects if o.animation_data and o.animation_data.action and o.name.startswith('CKPT_Visor')]
W = {o.name: o.matrix_world.copy() for o in anim}
for o in anim: o.animation_data_clear()
for o in sorted(anim, key=lambda o: 0 if o.parent is None else 1): o.matrix_world = W[o.name]; bpy.context.view_layer.update()
print('POSED', FR, sorted(W))
exec(open(r"C:\dev\do328jet\blender\tools\ck\pm\_pm_rend_bg.py", encoding='utf-8').read())
