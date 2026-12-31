@echo off
if exist "D:\do328_work\v128c\_dumpwin_done.txt" del "D:\do328_work\v128c\_dumpwin_done.txt"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "D:\do328_work\blend\DO328JET_Exterior_v128c_new.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\v128c\_v128c_dumpwin.py" -- "C:\dev\do328jet\_stage\v128c\win_objs.npz" > "D:\do328_work\v128c\log_dumpwin.txt" 2>&1
echo done > "D:\do328_work\v128c\_dumpwin_done.txt"
