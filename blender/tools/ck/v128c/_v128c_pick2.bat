@echo off
if exist "D:\do328_work\v128c\_pick2_done.txt" del "D:\do328_work\v128c\_pick2_done.txt"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "D:\do328_work\blend\DO328JET_Exterior_v128c_new.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\v128c\_v128c_pick2.py" -- "D:\do328_work\v128c\pick2.json" > "D:\do328_work\v128c\log_pick2.txt" 2>&1
echo done > "D:\do328_work\v128c\_pick2_done.txt"
