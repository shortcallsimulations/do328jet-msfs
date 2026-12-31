@echo off
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b --factory-startup --python "C:\dev\do328jet\blender\tools\ck\v110\_flex_probe.py" -- "C:\dev\do328jet\blender\_export_v110test\DO328JET_Exterior.gltf" "C:\dev\do328jet\blender\tools\ck\v110\_flex_probe.json" > "C:\dev\do328jet\blender\tools\ck\v110\_flex_probe.log" 2>&1
echo done > "C:\dev\do328jet\blender\tools\ck\v110\_flex_probe_done.txt"
