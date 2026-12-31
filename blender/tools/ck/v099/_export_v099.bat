@echo off
if not exist "C:\dev\do328jet\blender\_export_v099" mkdir "C:\dev\do328jet\blender\_export_v099"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --python "C:\dev\do328jet\blender\tools\ck\bc\_b_export_bg.py" -- "C:\dev\do328jet\blender\_export_v099" "C:\dev\do328jet\blender\tools\ck\v099\_export_v099_result.json" > "C:\dev\do328jet\blender\_export_v099\_log.txt" 2>&1
echo done > "C:\dev\do328jet\blender\_export_v099\DONE.txt"
