@echo off
echo start > "C:\dev\do328jet\blender\tools\ck\oh_uv\notch\_prev_started.txt"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior_notch2_tmp.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\oh_uv\notch\_oh_tex_prev.py" -- "C:\dev\do328jet\blender\tex\oh\n1" "C:\dev\do328jet\blender\review\oh_uv\n1" TX "C:\dev\do328jet\blender\tools\ck\oh_uv\views_dzus.json,C:\dev\do328jet\blender\tools\ck\oh_uv\views_ohtex.json,C:\dev\do328jet\blender\tools\ck\ohpb\views_ohpb.json" > "C:\dev\do328jet\blender\tools\ck\oh_uv\notch\_prev_n1.log" 2>&1
echo done > "C:\dev\do328jet\blender\tools\ck\oh_uv\notch\_prev_done.txt"
