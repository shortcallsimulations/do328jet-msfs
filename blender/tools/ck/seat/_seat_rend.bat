@echo off
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\view\_view_rend2.py" -- "C:\dev\do328jet\blender\tools\ck\seat\views_seat_top.json" "C:\dev\do328jet\blender\review\seat_rails" > "C:\dev\do328jet\blender\tools\ck\seat\_seat_rend.log" 2>&1
echo done > "C:\dev\do328jet\blender\tools\ck\seat\_seat_rend_done.txt"
