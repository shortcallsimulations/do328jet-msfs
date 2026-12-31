@echo off
if exist "D:\do328_work\aoahl\_r3_done.txt" del "D:\do328_work\aoahl\_r3_done.txt"
if exist "D:\do328_work\blend\DO328JET_Exterior_aoahl_tmp.blend" del "D:\do328_work\blend\DO328JET_Exterior_aoahl_tmp.blend"
if not exist "D:\do328_work\review\aoahl\r3" mkdir "D:\do328_work\review\aoahl\r3"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\aoahl\_aoahl_build.py" -- "D:\do328_work\blend\DO328JET_Exterior_aoahl_tmp.blend" "D:\do328_work\aoahl\_aoahl_build_r3.json" aoa,l08shift,hatchL > "D:\do328_work\aoahl\_build_r3_log.txt" 2>&1
if not exist "D:\do328_work\blend\DO328JET_Exterior_aoahl_tmp.blend" goto fin
for /L %%i in (1,1,80) do (
  if not exist "D:\do328_work\review\aoahl\r3\_seq_done_r3.txt" "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "D:\do328_work\blend\DO328JET_Exterior_aoahl_tmp.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\aoahl\_seq_rend.py" -- "C:\dev\do328jet\blender\tools\ck\aoahl\aoahl_seq_views.json" "D:\do328_work\review\aoahl\r3" r3 > "D:\do328_work\aoahl\_seq_r3_log.txt" 2>&1
)
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b --factory-startup --python "C:\dev\do328jet\blender\tools\ck\cab\_jpg_copy.py" -- "D:\do328_work\review\aoahl\r3" "C:\dev\do328jet\blender\review\_jpg\aoahl\r3" 1.0 > "D:\do328_work\aoahl\_jpg_r3_log.txt" 2>&1
:fin
echo done > "D:\do328_work\aoahl\_r3_done.txt"
