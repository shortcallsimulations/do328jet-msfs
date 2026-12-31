@echo off
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b --factory-startup --python "C:\dev\do328jet\blender\tools\ck\r19\_r19_view.py" -- "C:\dev\do328jet\blender\_v110view\model_v111\DO328JET_Exterior.gltf" "C:\dev\do328jet\blender\review\r19" before "C:\dev\do328jet\blender\tools\ck\r19\r19_views.json" > "C:\dev\do328jet\blender\tools\ck\r19\_view_before.log" 2>&1
echo done > "C:\dev\do328jet\blender\tools\ck\r19\_view_before_done.txt"
