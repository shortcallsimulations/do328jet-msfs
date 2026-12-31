@echo off
if not exist "D:\do328_work\review\r21e" mkdir "D:\do328_work\review\r21e"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "D:\do328_work\blend\DO328JET_Exterior_r20_tmp.blend" --python "C:\dev\do328jet\blender\tools\ck\r21\_r21_bagdoor_build.py" -- "D:\do328_work\blend\DO328JET_Exterior_r21e_tmp.blend" "D:\do328_work\r21\_r21e_build_result.json" 0.2975 > "D:\do328_work\r21\log_build_e.txt" 2>&1
if not exist "D:\do328_work\blend\DO328JET_Exterior_r21e_tmp.blend" goto end
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "D:\do328_work\blend\DO328JET_Exterior_r21e_tmp.blend" --python "C:\dev\do328jet\blender\tools\skin\_fus_uvdump.py" -- "D:\do328_work\r21\fus_uvdump_r21e.npz" > "D:\do328_work\r21\log_uvdump_e.txt" 2>&1
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "D:\do328_work\blend\DO328JET_Exterior_r21e_tmp.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\cab\_cab_rend_bg.py" -- "C:\dev\do328jet\blender\tools\ck\r21\r21_views.json" "D:\do328_work\review\r21e" after > "D:\do328_work\r21\log_after_e.txt" 2>&1
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b --factory-startup --python "C:\dev\do328jet\blender\tools\ck\cab\_jpg_copy.py" -- "D:\do328_work\review\r21e" "C:\dev\do328jet\blender\review\_jpg\r21e" 0.75 > "D:\do328_work\r21\log_jpg_e.txt" 2>&1
:end
echo done > "D:\do328_work\r21\_chain_e_done.txt"
