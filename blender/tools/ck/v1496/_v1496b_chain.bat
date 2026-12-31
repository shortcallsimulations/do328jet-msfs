@echo off
rem DO328JET v1.49.6 candidate: main bce87ba4 (v1.49.5) -> door / exit handle animation (fix_handles_anim_r1f: levers stay out while open) -> exterior clean-up (fix_cleanup_r1c) = D:\do328_work\hdl\cand1496b.blend
rem -> export chain (export, objhash, boot_skin_fix, skin_bind_fix, glass_fix, sanitize).  Nothing is deployed.
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set PY="C:\Program Files\Blender Foundation\Blender 5.2\5.2\python\bin\python.exe"
set CK=C:\dev\do328jet\blender\tools\ck
set W=D:\do328_work\hdl
set X=D:\do328_work\export\_export_v1496b
set S=C:\dev\do328jet\_stage\v1496
if not exist %S% mkdir %S%
echo start > %W%\chain1496b.log
if exist %X% rmdir /S /Q %X%
mkdir %X%
%BL% -b %W%\cand1496b.blend --python %CK%\v111\_b_export_alt.py -- %X% %W%\_export_result_1496b.json C:\dev\do328jet\blender\msfs_export.py > %W%\log_export_1496b.txt 2>&1
%BL% -b %W%\cand1496b.blend --factory-startup --python C:\dev\do328jet\_stage\v147\objhash.py -- %S%\objhash_v1496b.json > %W%\log_objhash_1496.txt 2>&1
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
if exist %S%\exp1496b rmdir /S /Q %S%\exp1496b
mkdir %S%\exp1496b
%PY% %CK%\v1451\gltf_sanitize.py %W%\glassfix\DO328JET_Exterior.gltf %S%\exp1496b\DO328JET_Exterior.gltf > %W%\log_san_ext.txt 2>&1
if exist %W%\san_int rmdir /S /Q %W%\san_int
mkdir %W%\san_int
%PY% %CK%\v1451\gltf_sanitize.py %X%\DO328JET_Interior.gltf %W%\san_int\DO328JET_Interior.gltf > %W%\log_san_int.txt 2>&1
%PY% %CK%\lin1\unweld.py %W%\san_int\DO328JET_Interior.gltf %S%\exp1496b\DO328JET_Interior.gltf > %W%\log_unweld.txt 2>&1
echo ALLDONE >> %W%\chain1496b.log
