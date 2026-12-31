# keep FUS_BellyFairing's stack in pipeline order after build_bays.py re-adds Bays/BaysClean at the end
import bpy
fb = bpy.data.objects['FUS_BellyFairing']
want = ['MLGBay', 'Bays', 'LandLights', 'BaysClean', 'CabinClear']
for i, n in enumerate([w for w in want if w in fb.modifiers]): fb.modifiers.move(fb.modifiers.find(n), i)
bpy.context.view_layer.update()
result = [m.name for m in fb.modifiers]
