@echo off
if not exist "D:\do328_work\v124f7" mkdir "D:\do328_work\v124f7"
if exist "D:\do328_work\v124f7\_gs_done.txt" del "D:\do328_work\v124f7\_gs_done.txt"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\v124f7\_v124f7_gs.py" -- "C:\dev\do328jet\blender\tools\ck\v124f7\gsend7.json" "D:\do328_work\blend\DO328JET_Exterior_v124f7_new.blend" "C:\dev\do328jet_model\DO328JET_Exterior.blend" > "D:\do328_work\v124f7\log_gs.txt" 2>&1
echo done > "D:\do328_work\v124f7\_gs_done.txt"
