@echo off
if not exist "D:\do328_work\v135" mkdir "D:\do328_work\v135"
if exist "D:\do328_work\v135\_build_done.txt" del "D:\do328_work\v135\_build_done.txt"
copy /Y "C:\dev\do328jet_model\DO328JET_Exterior.blend" "D:\do328_work\blend\DO328JET_Exterior_v135_base.blend" > nul
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "D:\do328_work\blend\DO328JET_Exterior_v135_base.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\v135\_v135_build.py" -- "C:\dev\do328jet\_stage\v135\v135_payload.json" "D:\do328_work\blend\DO328JET_Exterior_v135_new.blend" "D:\do328_work\v135\build_report.json" > "D:\do328_work\v135\log_build.txt" 2>&1
if not exist "D:\do328_work\export\_export_v135" mkdir "D:\do328_work\export\_export_v135"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "D:\do328_work\blend\DO328JET_Exterior_v135_new.blend" --python "C:\dev\do328jet\blender\tools\ck\v111\_b_export_alt.py" -- "D:\do328_work\export\_export_v135" "D:\do328_work\v135\_export_result.json" "C:\dev\do328jet\blender\msfs_export.py" > "D:\do328_work\v135\log_export.txt" 2>&1
echo done > "D:\do328_work\v135\_build_done.txt"
