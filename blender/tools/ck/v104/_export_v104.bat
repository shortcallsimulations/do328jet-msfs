@echo off
if not exist "C:\dev\do328jet\blender\_export_v104" mkdir "C:\dev\do328jet\blender\_export_v104"
if not exist "C:\dev\do328jet\blender\tools\ck\v104" mkdir "C:\dev\do328jet\blender\tools\ck\v104"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --python "C:\dev\do328jet\blender\tools\ck\bc\_b_export_bg.py" -- "C:\dev\do328jet\blender\_export_v104" "C:\dev\do328jet\blender\tools\ck\v104\_export_v104_result.json" > "C:\dev\do328jet\blender\_export_v104\_log.txt" 2>&1
echo done > "C:\dev\do328jet\blender\_export_v104\DONE.txt"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b --factory-startup --python "C:\dev\do328jet\blender\tools\ck\v104\_v104_check.py" > "C:\dev\do328jet\blender\tools\ck\v104\_check.log" 2>&1
echo done > "C:\dev\do328jet\blender\tools\ck\v104\_check_done.txt"
