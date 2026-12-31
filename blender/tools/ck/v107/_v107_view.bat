@echo off
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b --factory-startup --python "C:\dev\do328jet\blender\tools\ck\v107\_v107_view.py" -- "C:\dev\do328jet\blender\_v107view\model\DO328JET_Exterior.gltf" "C:\dev\do328jet\blender\review\v107view" t1 > "C:\dev\do328jet\blender\tools\ck\v107\_v107_view.log" 2>&1
echo done > "C:\dev\do328jet\blender\tools\ck\v107\_v107_view_done.txt"
