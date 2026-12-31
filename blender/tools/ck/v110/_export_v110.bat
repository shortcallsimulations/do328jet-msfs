@echo off
if not exist "C:\dev\do328jet\blender\_export_v110" mkdir "C:\dev\do328jet\blender\_export_v110"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --python "C:\dev\do328jet\blender\tools\ck\bc\_b_export_bg.py" -- "C:\dev\do328jet\blender\_export_v110" "C:\dev\do328jet\blender\tools\ck\v110\_export_v110_result.json" > "C:\dev\do328jet\blender\_export_v110\_log.txt" 2>&1
echo done > "C:\dev\do328jet\blender\_export_v110\DONE.txt"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b --factory-startup --python "C:\dev\do328jet\blender\tools\ck\v110\_v110_check.py" -- "C:\dev\do328jet\blender\_export_v110" "C:\dev\do328jet\blender\tools\ck\v110\_v110_check_result.json" > "C:\dev\do328jet\blender\tools\ck\v110\_check_final.log" 2>&1
echo done > "C:\dev\do328jet\blender\tools\ck\v110\_check_final_done.txt"
