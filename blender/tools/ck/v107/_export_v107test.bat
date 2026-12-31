@echo off
if not exist "C:\dev\do328jet\blender\_export_v107test" mkdir "C:\dev\do328jet\blender\_export_v107test"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --python "C:\dev\do328jet\blender\tools\ck\v107\_b_export_alt.py" -- "C:\dev\do328jet\blender\_export_v107test" "C:\dev\do328jet\blender\tools\ck\v107\_export_v107test_result.json" "C:\dev\do328jet\blender\tools\ck\v107\msfs_export_v107.py" > "C:\dev\do328jet\blender\_export_v107test\_log.txt" 2>&1
echo done > "C:\dev\do328jet\blender\_export_v107test\DONE.txt"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b --factory-startup --python "C:\dev\do328jet\blender\tools\ck\v107\_v107_check.py" > "C:\dev\do328jet\blender\tools\ck\v107\_check.log" 2>&1
echo done > "C:\dev\do328jet\blender\tools\ck\v107\_check_done.txt"
