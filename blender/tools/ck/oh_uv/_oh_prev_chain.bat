@echo off
echo start > "C:\dev\do328jet\blender\tools\ck\oh_uv\_prev_started.txt"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet\blender\review\oh_uv\DO328JET_review_oh_uv.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\oh_uv\_oh_tex_prev.py" -- "C:\dev\do328jet\blender\tex\oh\r1" "C:\dev\do328jet\blender\review\oh_uv\r1" TX "C:\dev\do328jet\blender\tools\ck\oh_uv\views_ohtex.json,C:\dev\do328jet\blender\tools\ck\ohpb\views_ohpb.json" > "C:\dev\do328jet\blender\tools\ck\oh_uv\_prev_r1.log" 2>&1
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\ltx\_ltx_rend2.py" -- "C:\dev\do328jet\blender\review\oh_uv\before" NOW "C:\dev\do328jet\blender\tools\ck\oh_uv\views_ohtex.json" > "C:\dev\do328jet\blender\tools\ck\oh_uv\_prev_before.log" 2>&1
echo done > "C:\dev\do328jet\blender\tools\ck\oh_uv\_prev_done.txt"
