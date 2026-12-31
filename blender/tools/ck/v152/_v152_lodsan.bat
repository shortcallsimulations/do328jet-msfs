@echo off
rem DO328JET v1.52: sanitize the cloud-built interior LODs (lod152_raw, from run152) into lod152 (as v1.50 / v1.51: gltf_sanitize per LOD)
set PY="C:\Program Files\Blender Foundation\Blender 5.2\5.2\python\bin\python.exe"
set CK=C:\dev\do328jet\blender\tools\ck
set R=C:\dev\do328jet\_stage\v152\lod152_raw
set O=C:\dev\do328jet\_stage\v152\lod152
if exist D:\do328_work\v152\lodsan.done del D:\do328_work\v152\lodsan.done
if not exist %O% mkdir %O%
for %%n in (01 02 03 04) do %PY% %CK%\v1451\gltf_sanitize.py %R%\DO328JET_Interior_LOD%%n.gltf %O%\DO328JET_Interior_LOD%%n.gltf > D:\do328_work\v152\log_lodsan_%%n.txt 2>&1
echo DONE > D:\do328_work\v152\lodsan.done
