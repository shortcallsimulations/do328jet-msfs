@echo off
if not exist "D:\do328_work\aoahl" mkdir "D:\do328_work\aoahl"
if exist "D:\do328_work\aoahl\_b1_done.txt" del "D:\do328_work\aoahl\_b1_done.txt"
if exist "D:\do328_work\blend\DO328JET_Exterior_aoahl_tmp.blend" del "D:\do328_work\blend\DO328JET_Exterior_aoahl_tmp.blend"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\aoahl\_aoahl_build.py" -- "D:\do328_work\blend\DO328JET_Exterior_aoahl_tmp.blend" "D:\do328_work\aoahl\_aoahl_build_r1.json" > "D:\do328_work\aoahl\_build_r1_log.txt" 2>&1
echo done > "D:\do328_work\aoahl\_b1_done.txt"
