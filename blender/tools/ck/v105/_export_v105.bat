@echo off
if not exist "C:\dev\do328jet\blender\_export_v105" mkdir "C:\dev\do328jet\blender\_export_v105"
if not exist "C:\dev\do328jet\blender\tools\ck\v105" mkdir "C:\dev\do328jet\blender\tools\ck\v105"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --python "C:\dev\do328jet\blender\tools\ck\bc\_b_export_bg.py" -- "C:\dev\do328jet\blender\_export_v105" "C:\dev\do328jet\blender\tools\ck\v105\_export_v105_result.json" > "C:\dev\do328jet\blender\_export_v105\_log.txt" 2>&1
echo done > "C:\dev\do328jet\blender\_export_v105\DONE.txt"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b --factory-startup --python "C:\dev\do328jet\blender\tools\ck\v105\_v105_check.py" > "C:\dev\do328jet\blender\tools\ck\v105\_check.log" 2>&1
echo done > "C:\dev\do328jet\blender\tools\ck\v105\_check_done.txt"
