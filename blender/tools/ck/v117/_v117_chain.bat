@echo off
if not exist "D:\do328_work\v117" mkdir "D:\do328_work\v117"
if not exist "D:\do328_work\export\_export_v117" mkdir "D:\do328_work\export\_export_v117"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "D:\do328_work\blend\DO328JET_Exterior_seatcfg_tmp.blend" --python "C:\dev\do328jet\blender\tools\ck\v117\_v117_finish.py" -- "C:\dev\do328jet_model\DO328JET_Exterior.blend" "D:\do328_work\blend\DO328JET_Exterior_v117_new.blend" "D:\do328_work\seatcfg\_seatcfg_build_r2.json" > "D:\do328_work\v117\log_finish.txt" 2>&1
if exist "D:\do328_work\blend\DO328JET_Exterior_v117_new.blend" "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "D:\do328_work\blend\DO328JET_Exterior_v117_new.blend" --python "C:\dev\do328jet\blender\tools\ck\v111\_b_export_alt.py" -- "D:\do328_work\export\_export_v117" "D:\do328_work\v117\_export_v117_result.json" "C:\dev\do328jet\blender\msfs_export.py" > "D:\do328_work\v117\log_export.txt" 2>&1
echo done > "D:\do328_work\v117\_chain_done.txt"
