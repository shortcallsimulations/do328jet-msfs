@echo off
if not exist "D:\do328_work\v124g" mkdir "D:\do328_work\v124g"
if exist "D:\do328_work\v124g\_gs_done.txt" del "D:\do328_work\v124g\_gs_done.txt"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\v124g\_v124g_gs.py" -- "C:\dev\do328jet\blender\tools\ck\v124g\gsend8.json" "C:\dev\do328jet\blender\tools\ck\v124g\closeout9.json" "D:\do328_work\blend\DO328JET_Exterior_v124g_new.blend" "C:\dev\do328jet_model\DO328JET_Exterior.blend" > "D:\do328_work\v124g\log_gs.txt" 2>&1
echo done > "D:\do328_work\v124g\_gs_done.txt"
