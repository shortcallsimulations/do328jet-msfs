@echo off
if not exist "C:\dev\do328jet\blender\_export_r19" mkdir "C:\dev\do328jet\blender\_export_r19"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior_r19_tmp.blend" --python "C:\dev\do328jet\blender\tools\ck\v111\_b_export_alt.py" -- "C:\dev\do328jet\blender\_export_r19" "C:\dev\do328jet\blender\tools\ck\r19\_export_r19_result.json" "C:\dev\do328jet\blender\tools\ck\r19\msfs_export_v112.py" > "C:\dev\do328jet\blender\_export_r19\_log.txt" 2>&1
echo done > "C:\dev\do328jet\blender\tools\ck\r19\_export_r19_done.txt"
