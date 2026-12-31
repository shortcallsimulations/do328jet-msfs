@echo off

if exist "D:\do328_work\v130\_c10_done.txt" del "D:\do328_work\v130\_c10_done.txt"

"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "D:\do328_work\blend\DO328JET_Exterior_v130b_new.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\v130\_v130c10_build.py" -- "C:\dev\do328jet\_stage\v130\v130c10_payload.json" "D:\do328_work\blend\DO328JET_Exterior_v130c10_new.blend" "D:\do328_work\v130\c10_report.json" > "D:\do328_work\v130\log_c10.txt" 2>&1

if not exist "D:\do328_work\export\_export_v130c10" mkdir "D:\do328_work\export\_export_v130c10"

"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "D:\do328_work\blend\DO328JET_Exterior_v130c10_new.blend" --python "C:\dev\do328jet\blender\tools\ck\v111\_b_export_alt.py" -- "D:\do328_work\export\_export_v130c10" "D:\do328_work\v130\_export_v130c10_result.json" "C:\dev\do328jet\blender\msfs_export.py" > "D:\do328_work\v130\log_export_c10.txt" 2>&1

echo done > "D:\do328_work\v130\_c10_done.txt"
