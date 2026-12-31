@echo off
if not exist "D:\do328_work\v118" mkdir "D:\do328_work\v118"
if not exist "D:\do328_work\export\_export_v118" mkdir "D:\do328_work\export\_export_v118"
if exist "D:\do328_work\v118\_chain_done.txt" del "D:\do328_work\v118\_chain_done.txt"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "D:\do328_work\blend\DO328JET_Exterior_cpm5_tmp.blend" --python "C:\dev\do328jet\blender\tools\ck\v118\_v118_finish.py" -- "C:\dev\do328jet_model\DO328JET_Exterior.blend" "D:\do328_work\blend\DO328JET_Exterior_v118_new.blend" "D:\do328_work\cpm5\_cpm5_build_r2.json" > "D:\do328_work\v118\log_finish.txt" 2>&1
if exist "D:\do328_work\blend\DO328JET_Exterior_v118_new.blend" "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "D:\do328_work\blend\DO328JET_Exterior_v118_new.blend" --python "C:\dev\do328jet\blender\tools\ck\v111\_b_export_alt.py" -- "D:\do328_work\export\_export_v118" "D:\do328_work\v118\_export_v118_result.json" "C:\dev\do328jet\blender\msfs_export.py" > "D:\do328_work\v118\log_export.txt" 2>&1
echo done > "D:\do328_work\v118\_chain_done.txt"
