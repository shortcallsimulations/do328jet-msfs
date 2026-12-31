@echo off
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set CK=C:\dev\do328jet\blender\tools\ck\v123
if exist "D:\do328_work\v123\_liner_done.txt" del "D:\do328_work\v123\_liner_done.txt"
%BL% -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --factory-startup --python "%CK%\_v123_liner.py" -- "D:\do328_work\v123\_liner_report.json" "D:\do328_work\blend\DO328JET_Exterior_v123_liner.blend" > "D:\do328_work\v123\log_liner.txt" 2>&1
echo done > "D:\do328_work\v123\_liner_done.txt"
