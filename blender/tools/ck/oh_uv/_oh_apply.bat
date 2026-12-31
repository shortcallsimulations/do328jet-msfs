@echo off
echo start > "C:\dev\do328jet\blender\tools\ck\oh_uv\_apply_started.txt"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\ped_uv\_tex_set_apply_bg.py" -- OH "C:\dev\do328jet_model\DO328JET_Exterior_texoh_new.blend" > "C:\dev\do328jet\blender\tools\ck\oh_uv\_apply.log" 2>&1
echo done > "C:\dev\do328jet\blender\tools\ck\oh_uv\_apply_done.txt"
