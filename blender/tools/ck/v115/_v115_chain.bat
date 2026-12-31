@echo off
if not exist "D:\do328_work\v115" mkdir "D:\do328_work\v115"
if not exist "D:\do328_work\export\_export_v115" mkdir "D:\do328_work\export\_export_v115"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "D:\do328_work\blend\DO328JET_Exterior_cpm3_tmp.blend" --python "C:\dev\do328jet\blender\tools\ck\v115\_v115_finish.py" -- "C:\dev\do328jet_model\DO328JET_Exterior.blend" "D:\do328_work\blend\DO328JET_Exterior_v115_new.blend" "D:\do328_work\cpm3\_cpm3_build_r2.json" > "D:\do328_work\v115\log_finish.txt" 2>&1
if exist "D:\do328_work\blend\DO328JET_Exterior_v115_new.blend" "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "D:\do328_work\blend\DO328JET_Exterior_v115_new.blend" --python "C:\dev\do328jet\blender\tools\ck\v111\_b_export_alt.py" -- "D:\do328_work\export\_export_v115" "D:\do328_work\v115\_export_v115_result.json" "C:\dev\do328jet\blender\msfs_export.py" > "D:\do328_work\v115\log_export.txt" 2>&1
echo done > "D:\do328_work\v115\_chain_done.txt"
