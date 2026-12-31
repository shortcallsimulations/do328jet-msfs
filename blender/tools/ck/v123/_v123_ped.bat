@echo off
if not exist "D:\do328_work\v123\ped" mkdir "D:\do328_work\v123\ped"
if exist "D:\do328_work\v123\_ped_done.txt" del "D:\do328_work\v123\_ped_done.txt"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\v123\_ped_rend_wb.py" -- "C:\dev\do328jet\blender\tools\ck\v123\ped_views.json" "D:\do328_work\v123\ped" main > "D:\do328_work\v123\log_ped.txt" 2>&1
echo done > "D:\do328_work\v123\_ped_done.txt"
