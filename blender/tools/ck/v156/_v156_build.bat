@echo off
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b C:\dev\do328jet_model\DO328JET_Exterior.blend --python "C:\dev\do328jet\blender\tools\ck\v156\v156_build.py" -- "C:\dev\do328jet\blender\tools\ck\gd\gd_uv.json" D:\do328_work\v156\v156.blend "C:\dev\do328jet\blender\tools\ck\gd\gd_hydcorner.json" > D:\do328_work\v156\_build_log.txt 2>&1
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b D:\do328_work\v156\v156.blend --python "C:\dev\do328jet\blender\tools\ck\v090\_fp.py" -- D:\do328_work\v156\fp_new.json > D:\do328_work\v156\_fp_new_log.txt 2>&1
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b C:\dev\do328jet_model\DO328JET_Exterior.blend --python "C:\dev\do328jet\blender\tools\ck\v090\_fp.py" -- D:\do328_work\v156\fp_main.json > D:\do328_work\v156\_fp_main_log.txt 2>&1
echo DONE > D:\do328_work\v156\_build.done
