@echo off
rem DO328JET v1.55: sanitize the cloud-built interior LODs (lod155_raw, from run153) into lod155 (as v1.50 / v1.51: gltf_sanitize per LOD)
set PY="C:\Program Files\Blender Foundation\Blender 5.2\5.2\python\bin\python.exe"
set CK=C:\dev\do328jet\blender\tools\ck
set R=C:\dev\do328jet\_stage\v155\lod155_raw
set O=C:\dev\do328jet\_stage\v155\lod155
if exist D:\do328_work\v155x\lodsan.done del D:\do328_work\v155x\lodsan.done
if not exist %O% mkdir %O%
for %%n in (01 02 03 04) do %PY% %CK%\v1451\gltf_sanitize.py %R%\DO328JET_Interior_LOD%%n.gltf %O%\DO328JET_Interior_LOD%%n.gltf > D:\do328_work\v155x\log_lodsan_%%n.txt 2>&1
echo DONE > D:\do328_work\v155x\lodsan.done
