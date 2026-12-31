@echo off
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "D:\do328_work\blend\DO328JET_Exterior_v128c_new.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\v128c\_v128c_pick.py" -- "D:\do328_work\v128c\pick.json" > "D:\do328_work\v128c\log_pick.txt" 2>&1
