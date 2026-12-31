
import bpy, sys, json
sys.path.insert(0, r"C:\dev\do328jet\blender\tools\ext5")
import _ext5_topo3 as P
r = P.run()
json.dump(r, open(r"C:\dev\do328jet\blender\tools\ext5\_topo3_test.json", 'w'), indent=1)
