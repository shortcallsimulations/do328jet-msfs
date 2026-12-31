@echo off
if not exist "D:\do328_work\v124h" mkdir "D:\do328_work\v124h"
if exist "D:\do328_work\v124h\_gs_done.txt" del "D:\do328_work\v124h\_gs_done.txt"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\v124h\_v124h_gs.py" -- "C:\dev\do328jet\blender\tools\ck\v124h\gsend10.json" "D:\do328_work\blend\DO328JET_Exterior_v124h_new.blend" "C:\dev\do328jet_model\DO328JET_Exterior.blend" > "D:\do328_work\v124h\log_gs.txt" 2>&1
echo done > "D:\do328_work\v124h\_gs_done.txt"
