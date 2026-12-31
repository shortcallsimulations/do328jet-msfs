@echo off
if exist "D:\do328_work\v130\_dumpck_done.txt" del "D:\do328_work\v130\_dumpck_done.txt"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\v130\_v130_dumpck.py" -- "C:\dev\do328jet\_stage\v130\ck_objs.npz" > "D:\do328_work\v130\log_dumpck.txt" 2>&1
echo done > "D:\do328_work\v130\_dumpck_done.txt"
