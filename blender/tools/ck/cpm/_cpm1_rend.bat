@echo off
if not exist "D:\do328_work\cpm" mkdir "D:\do328_work\cpm"
if not exist "D:\do328_work\review\cpm1" mkdir "D:\do328_work\review\cpm1"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\cab\_cab_rend_bg.py" -- "C:\dev\do328jet\blender\tools\ck\cpm\cab_cpm1_views.json" "D:\do328_work\review\cpm1" main > "D:\do328_work\cpm\_rend1_log.txt" 2>&1
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b --factory-startup --python "C:\dev\do328jet\blender\tools\ck\cab\_jpg_copy.py" -- "D:\do328_work\review\cpm1" "C:\dev\do328jet\blender\review\_jpg\cpm1" 1.0 > "D:\do328_work\cpm\_jpg1_log.txt" 2>&1
echo done > "D:\do328_work\cpm\_rend1_done.txt"
