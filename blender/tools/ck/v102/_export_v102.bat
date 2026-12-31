@echo off
if not exist "C:\dev\do328jet\blender\_export_v102" mkdir "C:\dev\do328jet\blender\_export_v102"
if not exist "C:\dev\do328jet\blender\tools\ck\v102" mkdir "C:\dev\do328jet\blender\tools\ck\v102"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --python "C:\dev\do328jet\blender\tools\ck\bc\_b_export_bg.py" -- "C:\dev\do328jet\blender\_export_v102" "C:\dev\do328jet\blender\tools\ck\v102\_export_v102_result.json" > "C:\dev\do328jet\blender\_export_v102\_log.txt" 2>&1
echo done > "C:\dev\do328jet\blender\_export_v102\DONE.txt"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b --factory-startup --python "C:\dev\do328jet\blender\tools\ck\v102\_v102_check.py" > "C:\dev\do328jet\blender\tools\ck\v102\_check.log" 2>&1
echo done > "C:\dev\do328jet\blender\tools\ck\v102\_check_done.txt"
