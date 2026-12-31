@echo off
if not exist "C:\dev\do328jet\blender\_export_v106" mkdir "C:\dev\do328jet\blender\_export_v106"
if not exist "C:\dev\do328jet\blender\tools\ck\v106" mkdir "C:\dev\do328jet\blender\tools\ck\v106"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --python "C:\dev\do328jet\blender\tools\ck\bc\_b_export_bg.py" -- "C:\dev\do328jet\blender\_export_v106" "C:\dev\do328jet\blender\tools\ck\v106\_export_v106_result.json" > "C:\dev\do328jet\blender\_export_v106\_log.txt" 2>&1
echo done > "C:\dev\do328jet\blender\_export_v106\DONE.txt"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b --factory-startup --python "C:\dev\do328jet\blender\tools\ck\v106\_v106_check.py" > "C:\dev\do328jet\blender\tools\ck\v106\_check.log" 2>&1
echo done > "C:\dev\do328jet\blender\tools\ck\v106\_check_done.txt"
