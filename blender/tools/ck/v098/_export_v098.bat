@echo off
if not exist "C:\dev\do328jet\blender\_export_v098" mkdir "C:\dev\do328jet\blender\_export_v098"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --python "C:\dev\do328jet\blender\tools\ck\bc\_b_export_bg.py" -- "C:\dev\do328jet\blender\_export_v098" "C:\dev\do328jet\blender\tools\ck\v098\_export_v098_result.json" > "C:\dev\do328jet\blender\_export_v098\_log.txt" 2>&1
echo done > "C:\dev\do328jet\blender\_export_v098\DONE.txt"
