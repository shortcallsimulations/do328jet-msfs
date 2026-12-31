@echo off
if not exist "D:\do328_work\export\_export_v128c" mkdir "D:\do328_work\export\_export_v128c"
if exist "D:\do328_work\v128c\_export_done.txt" del "D:\do328_work\v128c\_export_done.txt"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "D:\do328_work\blend\DO328JET_Exterior_v128c_new.blend" --python "C:\dev\do328jet\blender\tools\ck\v111\_b_export_alt.py" -- "D:\do328_work\export\_export_v128c" "D:\do328_work\v128c\_export_v128c_result.json" "C:\dev\do328jet\blender\msfs_export.py" > "D:\do328_work\v128c\log_export.txt" 2>&1
echo done > "D:\do328_work\v128c\_export_done.txt"
