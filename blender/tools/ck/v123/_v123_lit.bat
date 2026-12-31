@echo off
if not exist "D:\do328_work\v123" mkdir "D:\do328_work\v123"
if exist "D:\do328_work\v123\_lit_done.txt" del "D:\do328_work\v123\_lit_done.txt"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\v123\_v123_lit.py" -- "D:\do328_work\v123\_lit_report.json" "D:\do328_work\blend\DO328JET_Exterior_v123_lit.blend" > "D:\do328_work\v123\log_lit.txt" 2>&1
echo done > "D:\do328_work\v123\_lit_done.txt"
