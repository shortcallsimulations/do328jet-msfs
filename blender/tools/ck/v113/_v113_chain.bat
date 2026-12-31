@echo off
if not exist "D:\do328_work\v113" mkdir "D:\do328_work\v113"
if not exist "D:\do328_work\export\_export_v113" mkdir "D:\do328_work\export\_export_v113"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "D:\do328_work\blend\DO328JET_Exterior_r21e_tmp.blend" --python "C:\dev\do328jet\blender\tools\ck\v113\_v113_finish.py" -- "C:\dev\do328jet_model\DO328JET_Exterior.blend" "D:\do328_work\blend\DO328JET_Exterior_v113_new.blend" "D:\do328_work\r20\_r20_build_result.json" "D:\do328_work\r21\_r21e_build_result.json" > "D:\do328_work\v113\log_finish.txt" 2>&1
if exist "D:\do328_work\blend\DO328JET_Exterior_v113_new.blend" "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "D:\do328_work\blend\DO328JET_Exterior_v113_new.blend" --python "C:\dev\do328jet\blender\tools\ck\v111\_b_export_alt.py" -- "D:\do328_work\export\_export_v113" "D:\do328_work\v113\_export_v113_result.json" "C:\dev\do328jet\blender\msfs_export.py" > "D:\do328_work\v113\log_export.txt" 2>&1
echo done > "D:\do328_work\v113\_chain_done.txt"
