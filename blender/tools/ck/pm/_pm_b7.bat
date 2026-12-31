@echo off
echo start > "C:\dev\do328jet\blender\tools\ck\pm\_pm_b7_started.txt"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior_r13_tmp.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\pm\_pm_rend_bg.py" -- "C:\dev\do328jet\blender\tools\ck\pm\pm_b7.json" > "C:\dev\do328jet\blender\tools\ck\pm\_pm_b7.log" 2>&1
echo done > "C:\dev\do328jet\blender\tools\ck\pm\_pm_b7_done.txt"
