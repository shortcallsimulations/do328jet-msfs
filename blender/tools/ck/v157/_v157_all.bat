@echo off
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b D:\do328_work\audit\audit_r1.blend --python C:\dev\do328jet\blender\tools\ck\v157\v157_build.py -- C:\dev\do328jet\blender\tools\ck\v157\gd_uv_r5.json D:\do328_work\v157\v157_review.blend > D:\do328_work\v157\_build_log.txt 2>&1
call C:\dev\do328jet\blender\tools\ck\v157\_v157_chain.bat
