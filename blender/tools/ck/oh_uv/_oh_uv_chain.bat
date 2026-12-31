@echo off
echo start > "C:\dev\do328jet\blender\tools\ck\oh_uv\_chain_started.txt"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\oh_uv\_oh_uv_build.py" -- "C:\dev\do328jet\blender\review\oh_uv\DO328JET_review_oh_uv.blend" > "C:\dev\do328jet\blender\tools\ck\oh_uv\_uv_build.log" 2>&1
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet\blender\review\oh_uv\DO328JET_review_oh_uv.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\oh_uv\_oh_ao_bake.py" -- "C:\dev\do328jet\blender\tex\oh\OH_AO_2048.png" 2048 64 20 > "C:\dev\do328jet\blender\tools\ck\oh_uv\_ao_bake.log" 2>&1
echo done > "C:\dev\do328jet\blender\tools\ck\oh_uv\_chain_done.txt"
