@echo off
if not exist "D:\do328_work\gsx" mkdir "D:\do328_work\gsx"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\gsx\_gsx_measure.py" -- "D:\do328_work\gsx\measure.json" > "D:\do328_work\gsx\measure_log.txt" 2>&1
echo done > "D:\do328_work\gsx\_measure_done.txt"
