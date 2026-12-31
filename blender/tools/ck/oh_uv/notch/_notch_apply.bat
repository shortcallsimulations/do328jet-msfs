@echo off
echo start > "C:\dev\do328jet\blender\tools\ck\oh_uv\notch\_apply_started.txt"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior_notch2_tmp.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\ped_uv\_tex_set_apply_bg.py" -- OH "C:\dev\do328jet_model\DO328JET_Exterior_dzus_new.blend" "C:\dev\do328jet\blender\tools\ck\oh_uv\n1\_oh_uv_uvs.json" "C:\dev\do328jet\blender\tex\oh\n1" > "C:\dev\do328jet\blender\tools\ck\oh_uv\notch\_4_apply.log" 2>&1
echo done > "C:\dev\do328jet\blender\tools\ck\oh_uv\notch\_apply_done.txt"
