@echo off
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --python "C:\dev\do328jet\blender\tools\ck\r19\_r19_build.py" -- "C:\dev\do328jet_model\DO328JET_Exterior_r19_tmp.blend" "C:\dev\do328jet\blender\tools\ck\r19\ring_tris.json" "C:\dev\do328jet\blender\tools\ck\r19\_r19_build_result.json" > "C:\dev\do328jet\blender\tools\ck\r19\_r19_build.log" 2>&1
echo built > "C:\dev\do328jet\blender\tools\ck\r19\_chain_built.txt"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior_r19_tmp.blend" --python "C:\dev\do328jet\blender\tools\ck\v111\_b_export_alt.py" -- "C:\dev\do328jet\blender\_export_r19" "C:\dev\do328jet\blender\tools\ck\r19\_export_r19_result.json" "C:\dev\do328jet\blender\tools\ck\r19\msfs_export_v112.py" > "C:\dev\do328jet\blender\_export_r19\_log.txt" 2>&1
copy /Y "C:\dev\do328jet\blender\_export_r19\DO328JET_Exterior.gltf" "C:\dev\do328jet\blender\_r19view\model\" > nul
copy /Y "C:\dev\do328jet\blender\_export_r19\DO328JET_Exterior.bin" "C:\dev\do328jet\blender\_r19view\model\" > nul
echo exported > "C:\dev\do328jet\blender\tools\ck\r19\_chain_exported.txt"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b --factory-startup --python "C:\dev\do328jet\blender\tools\ck\r19\_r19_view.py" -- "C:\dev\do328jet\blender\_r19view\model\DO328JET_Exterior.gltf" "C:\dev\do328jet\blender\review\r19" after "C:\dev\do328jet\blender\tools\ck\r19\r19_views.json" > "C:\dev\do328jet\blender\tools\ck\r19\_view_after.log" 2>&1
echo done > "C:\dev\do328jet\blender\tools\ck\r19\_chain_done.txt"
