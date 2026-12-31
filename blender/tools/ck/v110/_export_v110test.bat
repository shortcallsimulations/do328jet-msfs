@echo off
if not exist "C:\dev\do328jet\blender\_export_v110test" mkdir "C:\dev\do328jet\blender\_export_v110test"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --python "C:\dev\do328jet\blender\tools\ck\v110\_b_export_alt.py" -- "C:\dev\do328jet\blender\_export_v110test" "C:\dev\do328jet\blender\tools\ck\v110\_export_v110test_result.json" "C:\dev\do328jet\blender\tools\ck\v110\msfs_export_v110.py" > "C:\dev\do328jet\blender\_export_v110test\_log.txt" 2>&1
echo done > "C:\dev\do328jet\blender\tools\ck\v110\_export_v110test_done.txt"
