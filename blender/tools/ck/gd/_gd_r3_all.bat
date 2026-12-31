@echo off
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b C:\dev\do328jet_model\DO328JET_Exterior.blend --python "C:\dev\do328jet\blender\tools\ck\gd\gd_build_r3.py" -- "C:\dev\do328jet\blender\tools\ck\gd\gd_uv.json" D:\do328_work\gd\gd_r3.blend > D:\do328_work\gd\_build_r3_log.txt 2>&1
call "C:\dev\do328jet\blender\tools\ck\gd\_gd_chain_r3.bat"
