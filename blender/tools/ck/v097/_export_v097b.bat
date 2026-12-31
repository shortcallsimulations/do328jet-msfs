@echo off
if not exist "C:\dev\do328jet\blender\_export_v097b" mkdir "C:\dev\do328jet\blender\_export_v097b"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --python "C:\dev\do328jet\blender\tools\ck\bc\_b_export_bg.py" -- "C:\dev\do328jet\blender\_export_v097b" "C:\dev\do328jet\blender\tools\ck\v097\_export_v097b_result.json" > "C:\dev\do328jet\blender\_export_v097b\_log.txt" 2>&1
echo done > "C:\dev\do328jet\blender\_export_v097b\DONE.txt"
