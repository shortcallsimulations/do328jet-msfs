@echo off
if not exist "D:\do328_work\v114" mkdir "D:\do328_work\v114"
if not exist "D:\do328_work\export\_export_v114" mkdir "D:\do328_work\export\_export_v114"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "D:\do328_work\blend\DO328JET_Exterior_cpm2_tmp.blend" --python "C:\dev\do328jet\blender\tools\ck\v114\_v114_finish.py" -- "C:\dev\do328jet_model\DO328JET_Exterior.blend" "D:\do328_work\blend\DO328JET_Exterior_v114_new.blend" "D:\do328_work\cpm2\_cpm2_build_r4.json" > "D:\do328_work\v114\log_finish.txt" 2>&1
if exist "D:\do328_work\blend\DO328JET_Exterior_v114_new.blend" "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "D:\do328_work\blend\DO328JET_Exterior_v114_new.blend" --python "C:\dev\do328jet\blender\tools\ck\v111\_b_export_alt.py" -- "D:\do328_work\export\_export_v114" "D:\do328_work\v114\_export_v114_result.json" "C:\dev\do328jet\blender\msfs_export.py" > "D:\do328_work\v114\log_export.txt" 2>&1
echo done > "D:\do328_work\v114\_chain_done.txt"
