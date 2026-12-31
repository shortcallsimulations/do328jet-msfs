@echo off
if not exist "C:\dev\do328jet\blender\_export_v097" mkdir "C:\dev\do328jet\blender\_export_v097"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --python "C:\dev\do328jet\blender\tools\ck\bc\_b_export_bg.py" -- "C:\dev\do328jet\blender\_export_v097" "C:\dev\do328jet\blender\tools\ck\v097\_export_v097_result.json" > "C:\dev\do328jet\blender\_export_v097\_log.txt" 2>&1
echo done > "C:\dev\do328jet\blender\_export_v097\DONE.txt"
