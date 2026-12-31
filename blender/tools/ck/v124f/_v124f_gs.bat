@echo off
if not exist "D:\do328_work\v124f" mkdir "D:\do328_work\v124f"
if exist "D:\do328_work\v124f\_gs_done.txt" del "D:\do328_work\v124f\_gs_done.txt"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\v124f\_v124f_gs.py" -- "C:\dev\do328jet\blender\tools\ck\v124f\gsend5.json" "D:\do328_work\blend\DO328JET_Exterior_v124f_new.blend" "C:\dev\do328jet_model\DO328JET_Exterior.blend" > "D:\do328_work\v124f\log_gs.txt" 2>&1
echo done > "D:\do328_work\v124f\_gs_done.txt"
