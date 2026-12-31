@echo off
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\pm\_pm_rend_bg.py" -- "C:\dev\do328jet\blender\tools\ck\pm\r15\pm_r15_before.json" > "C:\dev\do328jet\blender\tools\ck\pm\r15\_pm_r15_before.log" 2>&1
echo done > "C:\dev\do328jet\blender\tools\ck\pm\r15\_r15_before_done.txt"
