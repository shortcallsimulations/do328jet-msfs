@echo off
if exist "D:\do328_work\aoahl\_r3b_done.txt" del "D:\do328_work\aoahl\_r3b_done.txt"
del /q "D:\do328_work\review\aoahl\r3\r3_hatch_in_f*.png"
if exist "D:\do328_work\review\aoahl\r3\_seq_done_r3.txt" del "D:\do328_work\review\aoahl\r3\_seq_done_r3.txt"
for /L %%i in (1,1,40) do (
  if not exist "D:\do328_work\review\aoahl\r3\_seq_done_r3.txt" "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "D:\do328_work\blend\DO328JET_Exterior_aoahl_tmp.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\aoahl\_seq_rend.py" -- "C:\dev\do328jet\blender\tools\ck\aoahl\aoahl_seq_views.json" "D:\do328_work\review\aoahl\r3" r3 > "D:\do328_work\aoahl\_seq_r3b_log.txt" 2>&1
)
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b --factory-startup --python "C:\dev\do328jet\blender\tools\ck\cab\_jpg_copy.py" -- "D:\do328_work\review\aoahl\r3" "C:\dev\do328jet\blender\review\_jpg\aoahl\r3" 1.0 > "D:\do328_work\aoahl\_jpg_r3b_log.txt" 2>&1
echo done > "D:\do328_work\aoahl\_r3b_done.txt"
