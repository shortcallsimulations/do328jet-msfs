@echo off
if not exist "D:\do328_work\r21" mkdir "D:\do328_work\r21"
if not exist "D:\do328_work\review\r21" mkdir "D:\do328_work\review\r21"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "D:\do328_work\blend\DO328JET_Exterior_r20_tmp.blend" --python "C:\dev\do328jet\blender\tools\ck\r21\_r21_bagdoor_build.py" -- "D:\do328_work\blend\DO328JET_Exterior_r21_tmp.blend" "D:\do328_work\r21\_r21_build_result.json" 0.2975 > "D:\do328_work\r21\log_build.txt" 2>&1
if exist "D:\do328_work\blend\DO328JET_Exterior_r21_tmp.blend" "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "D:\do328_work\blend\DO328JET_Exterior_r21_tmp.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\cab\_cab_rend_bg.py" -- "C:\dev\do328jet\blender\tools\ck\r21\r21_views.json" "D:\do328_work\review\r21" after > "D:\do328_work\r21\log_after.txt" 2>&1
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "D:\do328_work\blend\DO328JET_Exterior_r20_tmp.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\cab\_cab_rend_bg.py" -- "C:\dev\do328jet\blender\tools\ck\r21\r21_views.json" "D:\do328_work\review\r21" before > "D:\do328_work\r21\log_before.txt" 2>&1
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b --factory-startup --python "C:\dev\do328jet\blender\tools\ck\cab\_jpg_copy.py" -- "D:\do328_work\review\r21" "C:\dev\do328jet\blender\review\_jpg\r21" 0.75 > "D:\do328_work\r21\log_jpg.txt" 2>&1
echo done > "D:\do328_work\r21\_chain_done.txt"
