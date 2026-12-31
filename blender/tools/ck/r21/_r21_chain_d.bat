@echo off
if not exist "D:\do328_work\review\r21d" mkdir "D:\do328_work\review\r21d"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "D:\do328_work\blend\DO328JET_Exterior_r20_tmp.blend" --python "C:\dev\do328jet\blender\tools\ck\r21\_r21_bagdoor_build.py" -- "D:\do328_work\blend\DO328JET_Exterior_r21d_tmp.blend" "D:\do328_work\r21\_r21d_build_result.json" 0.2975 > "D:\do328_work\r21\log_build_d.txt" 2>&1
if not exist "D:\do328_work\blend\DO328JET_Exterior_r21d_tmp.blend" goto end
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "D:\do328_work\blend\DO328JET_Exterior_r21d_tmp.blend" --python "C:\dev\do328jet\blender\tools\skin\_fus_uvdump.py" -- "D:\do328_work\r21\fus_uvdump_r21d.npz" > "D:\do328_work\r21\log_uvdump_d.txt" 2>&1
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "D:\do328_work\blend\DO328JET_Exterior_r21d_tmp.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\cab\_cab_rend_bg.py" -- "C:\dev\do328jet\blender\tools\ck\r21\r21_views.json" "D:\do328_work\review\r21d" after > "D:\do328_work\r21\log_after_d.txt" 2>&1
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b --factory-startup --python "C:\dev\do328jet\blender\tools\ck\cab\_jpg_copy.py" -- "D:\do328_work\review\r21d" "C:\dev\do328jet\blender\review\_jpg\r21d" 0.75 > "D:\do328_work\r21\log_jpg_d.txt" 2>&1
:end
echo done > "D:\do328_work\r21\_chain_d_done.txt"
