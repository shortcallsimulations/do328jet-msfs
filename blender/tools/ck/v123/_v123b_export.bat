@echo off
if not exist "D:\do328_work\export\_export_v123" mkdir "D:\do328_work\export\_export_v123"
if exist "D:\do328_work\v123\_export_b_done.txt" del "D:\do328_work\v123\_export_b_done.txt"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --python "C:\dev\do328jet\blender\tools\ck\v111\_b_export_alt.py" -- "D:\do328_work\export\_export_v123" "D:\do328_work\v123\_export_v123b_result.json" "C:\dev\do328jet\blender\msfs_export.py" > "D:\do328_work\v123\log_export.txt" 2>&1
echo done > "D:\do328_work\v123\_export_b_done.txt"
