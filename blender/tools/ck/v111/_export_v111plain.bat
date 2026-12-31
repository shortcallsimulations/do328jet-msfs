@echo off
set DO328_FLEX_OFF=1
if not exist "C:\dev\do328jet\blender\_export_v111plain" mkdir "C:\dev\do328jet\blender\_export_v111plain"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --python "C:\dev\do328jet\blender\tools\ck\v111\_b_export_alt.py" -- "C:\dev\do328jet\blender\_export_v111plain" "C:\dev\do328jet\blender\tools\ck\v111\_export_v111plain_result.json" "C:\dev\do328jet\blender\tools\ck\v111\msfs_export_v111.py" > "C:\dev\do328jet\blender\_export_v111plain\_log.txt" 2>&1
echo done > "C:\dev\do328jet\blender\tools\ck\v111\_export_v111plain_done.txt"
