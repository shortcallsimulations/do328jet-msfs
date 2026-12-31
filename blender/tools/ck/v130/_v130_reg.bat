@echo off
if exist "D:\do328_work\v130\_reg_done.txt" del "D:\do328_work\v130\_reg_done.txt"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\v130\_v130_reg.py" -- "D:\do328_work\blend\DO328JET_Exterior_v130a_new.blend" "D:\do328_work\v130\reg_report.json" > "D:\do328_work\v130\log_reg.txt" 2>&1
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "D:\do328_work\blend\DO328JET_Exterior_v130a_new.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\v130\_v130_dumpck.py" -- "C:\dev\do328jet\_stage\v130\ck_objs_a.npz" > "D:\do328_work\v130\log_dump_a.txt" 2>&1
echo done > "D:\do328_work\v130\_reg_done.txt"
