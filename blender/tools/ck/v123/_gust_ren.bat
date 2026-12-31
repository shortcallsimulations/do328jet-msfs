@echo off
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set CK=C:\dev\do328jet\blender\tools\ck\v123
if not exist "D:\do328_work\v123\gust" mkdir "D:\do328_work\v123\gust"
if exist "D:\do328_work\v123\_gust_done.txt" del "D:\do328_work\v123\_gust_done.txt"
%BL% -b "D:\do328_work\blend\DO328JET_Exterior_v123.blend" --factory-startup --python "%CK%\_ped_rend_wb.py" -- "%CK%\gust_views.json" "D:\do328_work\v123\gust" g > "D:\do328_work\v123\log_gust.txt" 2>&1
echo done > "D:\do328_work\v123\_gust_done.txt"
