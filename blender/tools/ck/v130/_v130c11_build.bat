@echo off

if exist "D:\do328_work\v130\_c11_done.txt" del "D:\do328_work\v130\_c11_done.txt"

"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "D:\do328_work\blend\DO328JET_Exterior_v130b_new.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\v130\_v130c10_build.py" -- "C:\dev\do328jet\_stage\v130\v130c11_payload.json" "D:\do328_work\blend\DO328JET_Exterior_v130c11_new.blend" "D:\do328_work\v130\c11_report.json" > "D:\do328_work\v130\log_c11.txt" 2>&1

if not exist "D:\do328_work\export\_export_v130c11" mkdir "D:\do328_work\export\_export_v130c11"

"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "D:\do328_work\blend\DO328JET_Exterior_v130c11_new.blend" --python "C:\dev\do328jet\blender\tools\ck\v111\_b_export_alt.py" -- "D:\do328_work\export\_export_v130c11" "D:\do328_work\v130\_export_v130c11_result.json" "C:\dev\do328jet\blender\msfs_export.py" > "D:\do328_work\v130\log_export_c11.txt" 2>&1

echo done > "D:\do328_work\v130\_c11_done.txt"
