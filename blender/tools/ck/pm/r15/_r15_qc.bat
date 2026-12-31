@echo off
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior_r15_tmp.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\pm\r15\_r15_quadchk_bg.py" -- "C:\dev\do328jet\blender\tools\ck\pm\r15\_r15_quadchk.json" > "C:\dev\do328jet\blender\tools\ck\pm\r15\_r15_quadchk.log" 2>&1
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\pm\r15\_r15_quadchk_bg.py" -- "C:\dev\do328jet\blender\tools\ck\pm\r15\_main_quadchk.json" > "C:\dev\do328jet\blender\tools\ck\pm\r15\_main_quadchk.log" 2>&1
echo done > "C:\dev\do328jet\blender\tools\ck\pm\r15\_r15_qc_done.txt"
