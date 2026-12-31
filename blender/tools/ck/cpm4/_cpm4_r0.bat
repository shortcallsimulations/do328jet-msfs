@echo off
if not exist "D:\do328_work\cpm4" mkdir "D:\do328_work\cpm4"
if not exist "D:\do328_work\review\cpm4\r0" mkdir "D:\do328_work\review\cpm4\r0"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\cab\_cab_rend_bg.py" -- "C:\dev\do328jet\blender\tools\ck\cpm4\cab_cpm4_views.json" "D:\do328_work\review\cpm4\r0" before > "D:\do328_work\cpm4\_rend_r0b_log.txt" 2>&1
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b --factory-startup --python "C:\dev\do328jet\blender\tools\ck\cab\_jpg_copy.py" -- "D:\do328_work\review\cpm4\r0" "C:\dev\do328jet\blender\review\_jpg\cpm4\r0" 1.0 > "D:\do328_work\cpm4\_jpg_r0_log.txt" 2>&1
echo done > "D:\do328_work\cpm4\_r0_done.txt"
