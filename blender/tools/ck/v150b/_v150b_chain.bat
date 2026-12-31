@echo off
rem DO328JET v1.50b candidate (exterior): door1 r1d (main door from inside: flip step stowed over T4 with placards + red handle placard,
rem + hatchL r1: LH exit REMOVE COVER AND PULL HANDLE text,
rem R4 recess) on cab5_r1b = D:\do328_work\door1\door1_r1e.blend -> export -> exterior post chain + sanitize; interior too (must equal v1.50).
rem Nothing is deployed.
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set PY="C:\Program Files\Blender Foundation\Blender 5.2\5.2\python\bin\python.exe"
set CK=C:\dev\do328jet\blender\tools\ck
set W=D:\do328_work\door1
set X=D:\do328_work\export\_export_v150b
set S=C:\dev\do328jet\_stage\v150b
if not exist %S% mkdir %S%
echo start > %W%\chain150b.log
if exist %X% rmdir /S /Q %X%
mkdir %X%
%BL% -b %W%\door1_r1e.blend --python %CK%\v111\_b_export_alt.py -- %X% %W%\_export_result_150b.json C:\dev\do328jet\blender\msfs_export.py > %W%\log_export_150b.txt 2>&1
%BL% -b %W%\door1_r1e.blend --factory-startup --python C:\dev\do328jet\_stage\v147\objhash.py -- %S%\objhash_v150b.json > %W%\log_objhash_150b.txt 2>&1
if exist %W%\bootfix rmdir /S /Q %W%\bootfix
mkdir %W%\bootfix
%PY% %CK%\v121\boot_skin_fix.py %X%\DO328JET_Exterior.gltf %W%\bootfix\DO328JET_Exterior.gltf > %W%\log_post0.txt 2>&1
if exist %W%\skinbind rmdir /S /Q %W%\skinbind
mkdir %W%\skinbind
%PY% %CK%\v122\skin_bind_fix.py %W%\bootfix\DO328JET_Exterior.gltf %W%\skinbind\DO328JET_Exterior.gltf > %W%\log_post1.txt 2>&1
if exist %W%\glassfix rmdir /S /Q %W%\glassfix
mkdir %W%\glassfix
%PY% %CK%\v122\glass_fix.py %W%\skinbind\DO328JET_Exterior.gltf %W%\glassfix\DO328JET_Exterior.gltf > %W%\log_post2.txt 2>&1
copy /Y %W%\skinbind\DO328JET_Exterior.bin %W%\glassfix\DO328JET_Exterior.bin > nul
if exist %S%\exp150b rmdir /S /Q %S%\exp150b
mkdir %S%\exp150b
%PY% %CK%\v1451\gltf_sanitize.py %W%\glassfix\DO328JET_Exterior.gltf %S%\exp150b\DO328JET_Exterior.gltf > %W%\log_san_ext.txt 2>&1
if exist %W%\san_int rmdir /S /Q %W%\san_int
mkdir %W%\san_int
%PY% %CK%\v1451\gltf_sanitize.py %X%\DO328JET_Interior.gltf %W%\san_int\DO328JET_Interior.gltf > %W%\log_san_int.txt 2>&1
%PY% %CK%\lin1\unweld.py %W%\san_int\DO328JET_Interior.gltf %S%\exp150b\DO328JET_Interior.gltf > %W%\log_unweld.txt 2>&1
echo ALLDONE >> %W%\chain150b.log
