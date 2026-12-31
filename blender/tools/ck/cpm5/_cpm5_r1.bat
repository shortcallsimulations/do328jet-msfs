@echo off
if not exist "D:\do328_work\review\cpm5\r1" mkdir "D:\do328_work\review\cpm5\r1"
if not exist "D:\do328_work\cpm5" mkdir "D:\do328_work\cpm5"
if exist "D:\do328_work\blend\DO328JET_Exterior_cpm5_tmp.blend" del "D:\do328_work\blend\DO328JET_Exterior_cpm5_tmp.blend"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\cpm5\_cpm5_build.py" -- "D:\do328_work\blend\DO328JET_Exterior_cpm5_tmp.blend" "D:\do328_work\cpm5\_cpm5_build_r1.json" > "D:\do328_work\cpm5\_build_r1_log.txt" 2>&1
if not exist "D:\do328_work\blend\DO328JET_Exterior_cpm5_tmp.blend" goto fin
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "D:\do328_work\blend\DO328JET_Exterior_cpm5_tmp.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\cab\_cab_rend_bg.py" -- "C:\dev\do328jet\blender\tools\ck\cpm5\cab_cpm5_views.json" "D:\do328_work\review\cpm5\r1" after > "D:\do328_work\cpm5\_rend_r1a_log.txt" 2>&1
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\cab\_cab_rend_bg.py" -- "C:\dev\do328jet\blender\tools\ck\cpm5\cab_cpm5_views.json" "D:\do328_work\review\cpm5\r1" before > "D:\do328_work\cpm5\_rend_r1b_log.txt" 2>&1
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b --factory-startup --python "C:\dev\do328jet\blender\tools\ck\cab\_jpg_copy.py" -- "D:\do328_work\review\cpm5\r1" "C:\dev\do328jet\blender\review\_jpg\cpm5\r1" 1.0 > "D:\do328_work\cpm5\_jpg_r1_log.txt" 2>&1
:fin
echo done > "D:\do328_work\cpm5\_r1_done.txt"
