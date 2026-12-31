@echo off
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b --factory-startup --python "C:\dev\do328jet\blender\tools\ck\v110\_v110_flexview.py" -- "C:\dev\do328jet\blender\_v110view\model\DO328JET_Exterior.gltf" "C:\dev\do328jet\blender\review\v110flex" f1 "C:\dev\do328jet\blender\tools\ck\v110\states.json" "C:\dev\do328jet\blender\tools\ck\v110\gif_frames.json" > "C:\dev\do328jet\blender\tools\ck\v110\_flexview.log" 2>&1
echo done > "C:\dev\do328jet\blender\tools\ck\v110\_flexview_done.txt"
