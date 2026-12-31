@echo off
if not exist "C:\dev\do328jet\blender\_export_v096" mkdir "C:\dev\do328jet\blender\_export_v096"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --python "C:\dev\do328jet\blender\tools\ck\bc\_b_export_bg.py" -- "C:\dev\do328jet\blender\_export_v096" "C:\dev\do328jet\blender\tools\ck\v096\_export_v096_result.json" > "C:\dev\do328jet\blender\_export_v096\_log.txt" 2>&1
echo done > "C:\dev\do328jet\blender\_export_v096\DONE.txt"
