@echo off
if not exist "D:\do328_work\v124" mkdir "D:\do328_work\v124"
if exist "D:\do328_work\v124\_gs_done.txt" del "D:\do328_work\v124\_gs_done.txt"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\v124\_v124_gs.py" -- "C:\dev\do328jet\blender\tools\ck\v124\gsend3.json" "D:\do328_work\blend\DO328JET_Exterior_v124_new.blend" "C:\dev\do328jet_model\DO328JET_Exterior.blend" > "D:\do328_work\v124\log_gs.txt" 2>&1
echo done > "D:\do328_work\v124\_gs_done.txt"
