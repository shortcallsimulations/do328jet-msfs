@echo off
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --python "C:\dev\do328jet\blender\tools\ck\view\_view_rend2.py" -- "C:\dev\do328jet\blender\tools\ck\view\views_pfd_top_before.json" "C:\dev\do328jet\blender\review\pfd_bezel2"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet\blender\review\pfd_bezel2\DO328JET_review_pfd_top.blend" --python "C:\dev\do328jet\blender\tools\ck\view\_view_rend2.py" -- "C:\dev\do328jet\blender\tools\ck\view\views_pfd_top_after.json" "C:\dev\do328jet\blender\review\pfd_bezel2\after"
echo ALL_DONE
