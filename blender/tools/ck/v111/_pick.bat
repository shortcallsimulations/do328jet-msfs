@echo off
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b --factory-startup --python "C:\dev\do328jet\blender\tools\ck\v111\_v111_pick.py" -- "C:\dev\do328jet\blender\_v110view\model\DO328JET_Exterior.gltf" "C:\dev\do328jet\blender\tools\ck\v111\_pick_belly.json" belly_gear_up 1220,230 1290,250 1200,430 1290,460 1165,400 1250,500 1300,330 > "C:\dev\do328jet\blender\tools\ck\v111\_pick.log" 2>&1
echo done > "C:\dev\do328jet\blender\tools\ck\v111\_pick_done.txt"
