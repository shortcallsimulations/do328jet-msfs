@echo off
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b D:\do328_work\panel3\panel3_r2.blend --factory-startup --python C:\dev\do328jet\blender\tools\ck\panel3\pick_r2_lines.py -- C:\dev\do328jet\blender\tools\ck\panel3\views_panel3.json D:\do328_work\panel3\pick_r2.json > D:\do328_work\panel3\log_pick_r2.txt 2>&1
echo DONE > D:\do328_work\panel3\pick_r2.done
