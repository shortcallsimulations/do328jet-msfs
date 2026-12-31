@echo off
if not exist "D:\do328_work\v116" mkdir "D:\do328_work\v116"
if not exist "D:\do328_work\export\_export_v116" mkdir "D:\do328_work\export\_export_v116"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "D:\do328_work\blend\DO328JET_Exterior_cpm4_tmp.blend" --python "C:\dev\do328jet\blender\tools\ck\v116\_v116_finish.py" -- "C:\dev\do328jet_model\DO328JET_Exterior.blend" "D:\do328_work\blend\DO328JET_Exterior_v116_new.blend" "D:\do328_work\cpm4\_cpm4_build_r2.json" > "D:\do328_work\v116\log_finish.txt" 2>&1
if exist "D:\do328_work\blend\DO328JET_Exterior_v116_new.blend" "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "D:\do328_work\blend\DO328JET_Exterior_v116_new.blend" --python "C:\dev\do328jet\blender\tools\ck\v111\_b_export_alt.py" -- "D:\do328_work\export\_export_v116" "D:\do328_work\v116\_export_v116_result.json" "C:\dev\do328jet\blender\msfs_export.py" > "D:\do328_work\v116\log_export.txt" 2>&1
echo done > "D:\do328_work\v116\_chain_done.txt"
