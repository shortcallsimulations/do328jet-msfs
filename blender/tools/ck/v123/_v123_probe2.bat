@echo off
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set CK=C:\dev\do328jet\blender\tools\ck\v123
if not exist "D:\do328_work\v123\gs2" mkdir "D:\do328_work\v123\gs2"
if exist "D:\do328_work\v123\_gs2_done.txt" del "D:\do328_work\v123\_gs2_done.txt"
%BL% -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --factory-startup --python "%CK%\_gs_probe.py" -- "%CK%\gs_args2.json" "D:\do328_work\v123\gs2" > "D:\do328_work\v123\log_gs2.txt" 2>&1
echo done > "D:\do328_work\v123\_gs2_done.txt"
