@echo off
if not exist "C:\dev\do328jet\blender\_export_v110test" mkdir "C:\dev\do328jet\blender\_export_v110test"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --python "C:\dev\do328jet\blender\tools\ck\v110\_b_export_alt.py" -- "C:\dev\do328jet\blender\_export_v110test" "C:\dev\do328jet\blender\tools\ck\v110\_export_v110test_result.json" "C:\dev\do328jet\blender\tools\ck\v110\msfs_export_v110.py" > "C:\dev\do328jet\blender\_export_v110test\_log.txt" 2>&1
echo done > "C:\dev\do328jet\blender\tools\ck\v110\_export_v110test_done.txt"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b --factory-startup --python "C:\dev\do328jet\blender\tools\ck\v110\_v110_flexview.py" -- "C:\dev\do328jet\blender\_export_v110test\DO328JET_Exterior.gltf" "C:\dev\do328jet\blender\review\v110flex" f1 "C:\dev\do328jet\blender\tools\ck\v110\states.json" "C:\dev\do328jet\blender\tools\ck\v110\gif_frames.json" > "C:\dev\do328jet\blender\tools\ck\v110\_flexview.log" 2>&1
echo done > "C:\dev\do328jet\blender\tools\ck\v110\_flexview_done.txt"
