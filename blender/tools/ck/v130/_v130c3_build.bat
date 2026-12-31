@echo off
if exist "D:\do328_work\v130\_c3_done.txt" del "D:\do328_work\v130\_c3_done.txt"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "D:\do328_work\blend\DO328JET_Exterior_v130b_new.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\v130\_v130c3_build.py" -- "C:\dev\do328jet\_stage\v130\v130c3_payload.json" "D:\do328_work\blend\DO328JET_Exterior_v130c3_new.blend" "D:\do328_work\v130\c3_report.json" > "D:\do328_work\v130\log_c3.txt" 2>&1
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "D:\do328_work\blend\DO328JET_Exterior_v130c3_new.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\v130\_v130_dumpck.py" -- "C:\dev\do328jet\_stage\v130\ck_objs_c3.npz" > "D:\do328_work\v130\log_dump_c3.txt" 2>&1
echo done > "D:\do328_work\v130\_c3_done.txt"
