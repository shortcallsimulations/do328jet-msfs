
import bpy, sys, json
sys.path.insert(0, r"C:\dev\do328jet\blender\tools\ext5")
import _ext5_items as I
r = {}
I.handles(r)
json.dump(r, open(r"C:\dev\do328jet\blender\tools\ext5\_handles_test.json", 'w'), indent=1)
