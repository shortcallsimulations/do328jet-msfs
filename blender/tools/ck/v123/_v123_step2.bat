@echo off
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set CK=C:\dev\do328jet\blender\tools\ck\v123
set W=D:\do328_work\v123
if not exist "%W%\ped_after" mkdir "%W%\ped_after"
if exist "%W%\_step2_done.txt" del "%W%\_step2_done.txt"
%BL% -b "D:\do328_work\blend\DO328JET_Exterior_v123_lit.blend" --factory-startup --python "%CK%\_v123_ped.py" -- "%W%\_ped_report.json" "D:\do328_work\blend\DO328JET_Exterior_v123.blend" > "%W%\log_pedfix.txt" 2>&1
%BL% -b "D:\do328_work\blend\DO328JET_Exterior_v123.blend" --factory-startup --python "%CK%\_ped_rend_wb.py" -- "%CK%\ped_views.json" "%W%\ped_after" v123 > "%W%\log_ped_after.txt" 2>&1
echo done > "%W%\_step2_done.txt"
