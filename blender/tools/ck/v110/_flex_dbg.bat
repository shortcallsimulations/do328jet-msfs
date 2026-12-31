@echo off
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b --factory-startup --python "C:\dev\do328jet\blender\tools\ck\v110\_flex_dbg.py" -- "C:\dev\do328jet\blender\_v110view\model\DO328JET_Exterior.gltf" "C:\dev\do328jet\blender\tools\ck\v110\_flex_dbg.json" > "C:\dev\do328jet\blender\tools\ck\v110\_flex_dbg.log" 2>&1
echo done > "C:\dev\do328jet\blender\tools\ck\v110\_flex_dbg_done.txt"
