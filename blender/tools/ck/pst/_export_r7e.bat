@echo off
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --python "C:\dev\do328jet\blender\tools\ck\bc\_b_export_bg.py" -- "C:\dev\do328jet\blender\_export_pst_r7e" "C:\dev\do328jet\blender\tools\ck\pst\_export_r7e_result.json" > "C:\dev\do328jet\blender\_export_pst_r7e\_log.txt" 2>&1
echo done > "C:\dev\do328jet\blender\_export_pst_r7e\DONE.txt"
