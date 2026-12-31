@echo off
if not exist "C:\dev\do328jet\blender\_export_v109" mkdir "C:\dev\do328jet\blender\_export_v109"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --python "C:\dev\do328jet\blender\tools\ck\bc\_b_export_bg.py" -- "C:\dev\do328jet\blender\_export_v109" "C:\dev\do328jet\blender\tools\ck\v109\_export_v109_result.json" > "C:\dev\do328jet\blender\_export_v109\_log.txt" 2>&1
echo done > "C:\dev\do328jet\blender\_export_v109\DONE.txt"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b --factory-startup --python "C:\dev\do328jet\blender\tools\ck\v109\_v109_check.py" -- "C:\dev\do328jet\blender\_export_v109" "C:\dev\do328jet\blender\tools\ck\v109\_v109_check_result.json" > "C:\dev\do328jet\blender\tools\ck\v109\_check_final.log" 2>&1
echo done > "C:\dev\do328jet\blender\tools\ck\v109\_check_final_done.txt"
