@echo off
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b --factory-startup --python "C:\dev\do328jet\blender\tools\ck\r19\_r19_view.py" -- "C:\dev\do328jet\blender\_r19view\model\DO328JET_Exterior.gltf" "C:\dev\do328jet\blender\review\r19" after "C:\dev\do328jet\blender\tools\ck\r19\r19_views.json" > "C:\dev\do328jet\blender\tools\ck\r19\_view_after.log" 2>&1
echo done > "C:\dev\do328jet\blender\tools\ck\r19\_view_after_done.txt"
