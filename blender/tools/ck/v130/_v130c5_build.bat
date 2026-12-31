@echo off
if exist "D:\do328_work\v130\_c5_done.txt" del "D:\do328_work\v130\_c5_done.txt"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "D:\do328_work\blend\DO328JET_Exterior_v130b_new.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\v130\_v130c3_build.py" -- "C:\dev\do328jet\_stage\v130\v130c5_payload.json" "D:\do328_work\blend\DO328JET_Exterior_v130c5_new.blend" "D:\do328_work\v130\c5_report.json" > "D:\do328_work\v130\log_c5.txt" 2>&1
if not exist "D:\do328_work\export\_export_v130c5" mkdir "D:\do328_work\export\_export_v130c5"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "D:\do328_work\blend\DO328JET_Exterior_v130c5_new.blend" --python "C:\dev\do328jet\blender\tools\ck\v111\_b_export_alt.py" -- "D:\do328_work\export\_export_v130c5" "D:\do328_work\v130\_export_v130c5_result.json" "C:\dev\do328jet\blender\msfs_export.py" > "D:\do328_work\v130\log_export_c5.txt" 2>&1
echo done > "D:\do328_work\v130\_c5_done.txt"
