@echo off
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b --factory-startup --python "C:\dev\do328jet\blender\tools\ck\v109\_v109_view.py" -- "C:\dev\do328jet\blender\_v109view\model\DO328JET_Exterior.gltf" "C:\dev\do328jet\blender\review\v109view" t2 > "C:\dev\do328jet\blender\tools\ck\v109\_view2.log" 2>&1
echo done > "C:\dev\do328jet\blender\tools\ck\v109\_view2_done.txt"
