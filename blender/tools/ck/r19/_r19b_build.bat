@echo off
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --python "C:\dev\do328jet\blender\tools\ck\r19\_r19_build.py" -- "C:\dev\do328jet_model\DO328JET_Exterior_r19b_tmp.blend" "C:\dev\do328jet\blender\tools\ck\r19\ring_tris_b.json" "C:\dev\do328jet\blender\tools\ck\r19\_r19b_build_result.json"
echo done > "C:\dev\do328jet\blender\tools\ck\r19\_r19b_build_done.txt"
