@echo off
if not exist "D:\do328_work\review\cpm5\r0" mkdir "D:\do328_work\review\cpm5\r0"
if not exist "D:\do328_work\cpm5" mkdir "D:\do328_work\cpm5"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\cab\_cab_rend_bg.py" -- "C:\dev\do328jet\blender\tools\ck\cpm5\cab_cpm5_views.json" "D:\do328_work\review\cpm5\r0" before > "D:\do328_work\cpm5\_rend_r0_log.txt" 2>&1
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b --factory-startup --python "C:\dev\do328jet\blender\tools\ck\cab\_jpg_copy.py" -- "D:\do328_work\review\cpm5\r0" "C:\dev\do328jet\blender\review\_jpg\cpm5\r0" 1.0 > "D:\do328_work\cpm5\_jpg_r0_log.txt" 2>&1
echo done > "D:\do328_work\cpm5\_r0_done.txt"
