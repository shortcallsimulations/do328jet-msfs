@echo off
if not exist "D:\do328_work\v119" mkdir "D:\do328_work\v119"
if not exist "D:\do328_work\export\_export_v119" mkdir "D:\do328_work\export\_export_v119"
if exist "D:\do328_work\v119\_chain_done.txt" del "D:\do328_work\v119\_chain_done.txt"
if exist "D:\do328_work\blend\DO328JET_Exterior_aoa_tmp.blend" del "D:\do328_work\blend\DO328JET_Exterior_aoa_tmp.blend"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\aoahl\_aoahl_build.py" -- "D:\do328_work\blend\DO328JET_Exterior_aoa_tmp.blend" "D:\do328_work\v119\_aoa_build.json" aoa > "D:\do328_work\v119\log_build.txt" 2>&1
if not exist "D:\do328_work\blend\DO328JET_Exterior_aoa_tmp.blend" goto fin
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "D:\do328_work\blend\DO328JET_Exterior_aoa_tmp.blend" --python "C:\dev\do328jet\blender\tools\ck\v119\_v119_finish.py" -- "C:\dev\do328jet_model\DO328JET_Exterior.blend" "D:\do328_work\blend\DO328JET_Exterior_v119_new.blend" "D:\do328_work\v119\_aoa_build.json" > "D:\do328_work\v119\log_finish.txt" 2>&1
if exist "D:\do328_work\blend\DO328JET_Exterior_v119_new.blend" "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "D:\do328_work\blend\DO328JET_Exterior_v119_new.blend" --python "C:\dev\do328jet\blender\tools\ck\v111\_b_export_alt.py" -- "D:\do328_work\export\_export_v119" "D:\do328_work\v119\_export_v119_result.json" "C:\dev\do328jet\blender\msfs_export.py" > "D:\do328_work\v119\log_export.txt" 2>&1
:fin
echo done > "D:\do328_work\v119\_chain_done.txt"
