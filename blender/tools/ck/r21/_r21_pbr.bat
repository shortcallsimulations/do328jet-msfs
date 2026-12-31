@echo off
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "D:\do328_work\blend\DO328JET_Exterior_r21c_tmp.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\r21\_fus_pbr_view_r21.py" -- "C:\dev\do328jet_tex\export\_r21_preview_gltf" "D:\do328_work\review\r21_pbr" r21 all > "D:\do328_work\r21\log_pbr.txt" 2>&1
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "D:\do328_work\blend\DO328JET_Exterior_r20_tmp.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\r21\_fus_pbr_view_r21.py" -- "C:\dev\do328jet_tex\export\_preview_fus_r9b" "D:\do328_work\review\r21_pbr" old all > "D:\do328_work\r21\log_pbr_old.txt" 2>&1
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b --factory-startup --python "C:\dev\do328jet\blender\tools\ck\cab\_jpg_copy.py" -- "D:\do328_work\review\r21_pbr" "C:\dev\do328jet\blender\review\_jpg\r21_pbr" 0.8 > "D:\do328_work\r21\log_jpg_pbr.txt" 2>&1
echo done > "D:\do328_work\r21\_pbr_done.txt"
