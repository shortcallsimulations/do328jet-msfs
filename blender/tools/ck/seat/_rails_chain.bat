@echo off
echo start > "C:\dev\do328jet\blender\tools\ck\seat\_rails_started.txt"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\seat\seat_rails_bg.py" -- "C:\dev\do328jet_model\DO328JET_Exterior_rails_new.blend" 2.0 > "C:\dev\do328jet\blender\tools\ck\seat\_rails_build.log" 2>&1
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior_rails_new.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\view\_view_rend2.py" -- "C:\dev\do328jet\blender\tools\ck\seat\views_seat_top.json" "C:\dev\do328jet\blender\review\seat_rails\after" > "C:\dev\do328jet\blender\tools\ck\seat\_rails_rend.log" 2>&1
echo done > "C:\dev\do328jet\blender\tools\ck\seat\_rails_done.txt"
