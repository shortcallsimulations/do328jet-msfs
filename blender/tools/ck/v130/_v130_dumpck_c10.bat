@echo off

if exist "D:\do328_work\v130\_dumpck_c10_done.txt" del "D:\do328_work\v130\_dumpck_c10_done.txt"

"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "D:\do328_work\blend\DO328JET_Exterior_v130c10_new.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\v130\_v130_dumpck.py" -- "C:\dev\do328jet\_stage\v130\ck_objs_c10.npz" > "D:\do328_work\v130\log_dumpck_c10.txt" 2>&1

echo done > "D:\do328_work\v130\_dumpck_c10_done.txt"
