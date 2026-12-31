@echo off
if not exist "D:\do328_work\review\r21b" mkdir "D:\do328_work\review\r21b"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "D:\do328_work\blend\DO328JET_Exterior_r20_tmp.blend" --python "C:\dev\do328jet\blender\tools\ck\r21\_r21_bagdoor_build.py" -- "D:\do328_work\blend\DO328JET_Exterior_r21b_tmp.blend" "D:\do328_work\r21\_r21b_build_result.json" 0.2975 > "D:\do328_work\r21\log_build_b.txt" 2>&1
if exist "D:\do328_work\blend\DO328JET_Exterior_r21b_tmp.blend" "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "D:\do328_work\blend\DO328JET_Exterior_r21b_tmp.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\cab\_cab_rend_bg.py" -- "C:\dev\do328jet\blender\tools\ck\r21\r21_views.json" "D:\do328_work\review\r21b" after > "D:\do328_work\r21\log_after_b.txt" 2>&1
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b --factory-startup --python "C:\dev\do328jet\blender\tools\ck\cab\_jpg_copy.py" -- "D:\do328_work\review\r21b" "C:\dev\do328jet\blender\review\_jpg\r21b" 0.75 > "D:\do328_work\r21\log_jpg_b.txt" 2>&1
echo done > "D:\do328_work\r21\_chain_b_done.txt"
