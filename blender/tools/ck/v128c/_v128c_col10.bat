@echo off
if not exist "D:\do328_work\v128c" mkdir "D:\do328_work\v128c"
if exist "D:\do328_work\v128c\_col10_done.txt" del "D:\do328_work\v128c\_col10_done.txt"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "D:\do328_work\blend\DO328JET_Exterior_v128_new.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\v128c\_v128c_col10.py" -- "D:\do328_work\blend\DO328JET_Exterior_v128c_new.blend" "D:\do328_work\blend\DO328JET_Exterior_v128_new.blend" "C:\dev\do328jet\blender\tools\ck\v128c\gsend12.json" > "D:\do328_work\v128c\log_col10.txt" 2>&1
set S="C:\dev\do328jet\blender\tools\ck\v128\_v128_rend.py"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "D:\do328_work\blend\DO328JET_Exterior_v128c_new.blend" --factory-startup --python %S% -- "D:\do328_work\v128\rend" col10 > "D:\do328_work\v128c\log_rend10.txt" 2>&1
echo done > "D:\do328_work\v128c\_col10_done.txt"
