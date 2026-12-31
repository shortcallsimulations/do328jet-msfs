@echo off
if not exist "D:\do328_work\review\cpm4\r2" mkdir "D:\do328_work\review\cpm4\r2"
if exist "D:\do328_work\blend\DO328JET_Exterior_cpm4_tmp.blend" del "D:\do328_work\blend\DO328JET_Exterior_cpm4_tmp.blend"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\cpm4\_cpm4_build.py" -- "D:\do328_work\blend\DO328JET_Exterior_cpm4_tmp.blend" "D:\do328_work\cpm4\_cpm4_build_r2.json" > "D:\do328_work\cpm4\_build_r2_log.txt" 2>&1
if not exist "D:\do328_work\blend\DO328JET_Exterior_cpm4_tmp.blend" goto fin
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "D:\do328_work\blend\DO328JET_Exterior_cpm4_tmp.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\cab\_cab_rend_bg.py" -- "C:\dev\do328jet\blender\tools\ck\cpm4\cab_cpm4_views.json" "D:\do328_work\review\cpm4\r2" after > "D:\do328_work\cpm4\_rend_r2a_log.txt" 2>&1
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\cab\_cab_rend_bg.py" -- "C:\dev\do328jet\blender\tools\ck\cpm4\cab_cpm4_views.json" "D:\do328_work\review\cpm4\r2" before > "D:\do328_work\cpm4\_rend_r2b_log.txt" 2>&1
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b --factory-startup --python "C:\dev\do328jet\blender\tools\ck\cab\_jpg_copy.py" -- "D:\do328_work\review\cpm4\r2" "C:\dev\do328jet\blender\review\_jpg\cpm4\r2" 1.0 > "D:\do328_work\cpm4\_jpg_r2_log.txt" 2>&1
:fin
echo done > "D:\do328_work\cpm4\_r2_done.txt"
