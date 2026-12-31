@echo off
if exist "D:\do328_work\v130\_c12_done.txt" del "D:\do328_work\v130\_c12_done.txt"
copy /Y "C:\dev\do328jet_model\DO328JET_Exterior.blend" "D:\do328_work\blend\DO328JET_Exterior_v130c12_base.blend" > nul
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "D:\do328_work\blend\DO328JET_Exterior_v130c12_base.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\v130\_v130c12_build.py" -- "C:\dev\do328jet\_stage\v130\v130c12_payload.json" "D:\do328_work\blend\DO328JET_Exterior_v130c12_new.blend" "D:\do328_work\v130\c12_report.json" > "D:\do328_work\v130\log_c12.txt" 2>&1
if not exist "D:\do328_work\export\_export_v130c12" mkdir "D:\do328_work\export\_export_v130c12"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "D:\do328_work\blend\DO328JET_Exterior_v130c12_new.blend" --python "C:\dev\do328jet\blender\tools\ck\v111\_b_export_alt.py" -- "D:\do328_work\export\_export_v130c12" "D:\do328_work\v130\_export_v130c12_result.json" "C:\dev\do328jet\blender\msfs_export.py" > "D:\do328_work\v130\log_export_c12.txt" 2>&1
echo done > "D:\do328_work\v130\_c12_done.txt"
