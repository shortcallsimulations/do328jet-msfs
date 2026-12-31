@echo off
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\pm\r15\_r15_apply.py" -- apply_bg "C:\dev\do328jet_model\DO328JET_Exterior_r15_tmp.blend" all "C:\dev\do328jet\blender\tools\ck\pm\r15\r15_guard.json" > "C:\dev\do328jet\blender\tools\ck\pm\r15\_r15_apply.log" 2>&1
echo done > "C:\dev\do328jet\blender\tools\ck\pm\r15\_r15_apply_done.txt"
