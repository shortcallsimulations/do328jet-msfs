@echo off
if not exist "D:\do328_work\v136" mkdir "D:\do328_work\v136"
if exist "D:\do328_work\v136\_build_done.txt" del "D:\do328_work\v136\_build_done.txt"
copy /Y "C:\dev\do328jet_model\DO328JET_Exterior.blend" "D:\do328_work\blend\DO328JET_Exterior_v136_base.blend" > nul
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "D:\do328_work\blend\DO328JET_Exterior_v136_base.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\v136\_v136_build.py" -- "C:\dev\do328jet\_stage\v136\v136_payload.json" "D:\do328_work\blend\DO328JET_Exterior_v136_new.blend" "D:\do328_work\v136\build_report.json" > "D:\do328_work\v136\log_build.txt" 2>&1
if not exist "D:\do328_work\export\_export_v136" mkdir "D:\do328_work\export\_export_v136"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "D:\do328_work\blend\DO328JET_Exterior_v136_new.blend" --python "C:\dev\do328jet\blender\tools\ck\v111\_b_export_alt.py" -- "D:\do328_work\export\_export_v136" "D:\do328_work\v136\_export_result.json" "C:\dev\do328jet\blender\msfs_export.py" > "D:\do328_work\v136\log_export.txt" 2>&1
echo done > "D:\do328_work\v136\_build_done.txt"
