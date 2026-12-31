@echo off
if exist "D:\do328_work\v135\_dumpck_done.txt" del "D:\do328_work\v135\_dumpck_done.txt"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "D:\do328_work\blend\DO328JET_Exterior_v135_new.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\v130\_v130_dumpck.py" -- "C:\dev\do328jet\_stage\v135\ck_objs_v135.npz" > "D:\do328_work\v135\log_dumpck.txt" 2>&1
echo done > "D:\do328_work\v135\_dumpck_done.txt"
