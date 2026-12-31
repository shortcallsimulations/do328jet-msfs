@echo off
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set CK=C:\dev\do328jet\blender\tools\ck\v123
if not exist "D:\do328_work\v123\gs" mkdir "D:\do328_work\v123\gs"
if exist "D:\do328_work\v123\_gs_done.txt" del "D:\do328_work\v123\_gs_done.txt"
%BL% -b "D:\do328_work\blend\DO328JET_Exterior_v123.blend" --factory-startup --python "%CK%\_gs_probe.py" -- "%CK%\gs_args.json" "D:\do328_work\v123\gs" > "D:\do328_work\v123\log_gs.txt" 2>&1
echo done > "D:\do328_work\v123\_gs_done.txt"
call "%CK%\_gust_ren.bat"
