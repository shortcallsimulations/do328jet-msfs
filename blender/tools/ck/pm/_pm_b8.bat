@echo off
echo start > "C:\dev\do328jet\blender\tools\ck\pm\_pm_b8_started.txt"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\pm\_pm_rend_bg.py" -- "C:\dev\do328jet\blender\tools\ck\pm\pm_b8.json" > "C:\dev\do328jet\blender\tools\ck\pm\_pm_b8.log" 2>&1
echo done > "C:\dev\do328jet\blender\tools\ck\pm\_pm_b8_done.txt"
