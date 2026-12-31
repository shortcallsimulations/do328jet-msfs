@echo off
if not exist "D:\do328_work\v128b" mkdir "D:\do328_work\v128b"
if exist "D:\do328_work\v128b\_fair_done.txt" del "D:\do328_work\v128b\_fair_done.txt"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "D:\do328_work\blend\DO328JET_Exterior_v128_new.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\v128b\_v128b_fair.py" -- "C:\dev\do328jet\blender\tools\ck\v128b" "D:\do328_work\blend\DO328JET_Exterior_v128b_new.blend" "D:\do328_work\blend\DO328JET_Exterior_v128_new.blend" > "D:\do328_work\v128b\log_fair.txt" 2>&1
set S="C:\dev\do328jet\blender\tools\ck\v128\_v128_rend.py"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "D:\do328_work\blend\DO328JET_Exterior_v128b_new.blend" --factory-startup --python %S% -- "D:\do328_work\v128\rend" fair > "D:\do328_work\v128b\log_rend.txt" 2>&1
echo done > "D:\do328_work\v128b\_fair_done.txt"
