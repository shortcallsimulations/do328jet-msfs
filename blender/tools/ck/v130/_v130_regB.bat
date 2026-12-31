@echo off
if exist "D:\do328_work\v130\_regB_done.txt" del "D:\do328_work\v130\_regB_done.txt"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "D:\do328_work\blend\DO328JET_Exterior_v130a_new.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\v130\_v130_regB.py" -- "D:\do328_work\blend\DO328JET_Exterior_v130b_new.blend" "D:\do328_work\v130\regB_report.json" > "D:\do328_work\v130\log_regB.txt" 2>&1
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "D:\do328_work\blend\DO328JET_Exterior_v130b_new.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\v130\_v130_dumpck.py" -- "C:\dev\do328jet\_stage\v130\ck_objs_b.npz" > "D:\do328_work\v130\log_dump_b.txt" 2>&1
echo done > "D:\do328_work\v130\_regB_done.txt"
