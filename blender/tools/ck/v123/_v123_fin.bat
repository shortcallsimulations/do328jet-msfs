@echo off
if exist "D:\do328_work\v123\_fin_done.txt" del "D:\do328_work\v123\_fin_done.txt"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "D:\do328_work\blend\DO328JET_Exterior_v123.blend" --python "C:\dev\do328jet\blender\tools\ck\v123\_v123_finish.py" -- "C:\dev\do328jet_model\DO328JET_Exterior.blend" "D:\do328_work\blend\DO328JET_Exterior_v123_new.blend" "D:\do328_work\v123\_lit_report.json" "D:\do328_work\v123\_ped_report.json" > "D:\do328_work\v123\log_fin.txt" 2>&1
echo done > "D:\do328_work\v123\_fin_done.txt"
