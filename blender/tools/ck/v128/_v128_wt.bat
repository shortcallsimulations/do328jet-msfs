@echo off
if not exist "D:\do328_work\v128" mkdir "D:\do328_work\v128"
if exist "D:\do328_work\v128\_wt_done.txt" del "D:\do328_work\v128\_wt_done.txt"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\v128\_v128_wt.py" -- "C:\dev\do328jet\blender\tools\ck\v128" "C:\dev\do328jet\blender\tools\ck\v128\gsend11.json" "D:\do328_work\blend\DO328JET_Exterior_v128_new.blend" "C:\dev\do328jet_model\DO328JET_Exterior.blend" > "D:\do328_work\v128\log_wt.txt" 2>&1
echo done > "D:\do328_work\v128\_wt_done.txt"
