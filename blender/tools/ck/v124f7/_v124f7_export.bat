@echo off
if not exist "D:\do328_work\export\_export_v124f7" mkdir "D:\do328_work\export\_export_v124f7"
if exist "D:\do328_work\v124f7\_export_done.txt" del "D:\do328_work\v124f7\_export_done.txt"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "D:\do328_work\blend\DO328JET_Exterior_v124f7_new.blend" --python "C:\dev\do328jet\blender\tools\ck\v111\_b_export_alt.py" -- "D:\do328_work\export\_export_v124f7" "D:\do328_work\v124f7\_export_v124f7_result.json" "C:\dev\do328jet\blender\msfs_export.py" > "D:\do328_work\v124f7\log_export.txt" 2>&1
echo done > "D:\do328_work\v124f7\_export_done.txt"
