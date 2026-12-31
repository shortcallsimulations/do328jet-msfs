@echo off
rem DO328JET v1.49.4 candidate: base b6aa3e18 -> hyd doors r6 (vent removed, sight windows both doors, pins) -> flap-track slot r3 -> door seals r1e (exterior only)
rem -> export chain (export, objhash, boot_skin_fix, skin_bind_fix, glass_fix, sanitize).  Nothing is deployed.
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set PY="C:\Program Files\Blender Foundation\Blender 5.2\5.2\python\bin\python.exe"
set CK=C:\dev\do328jet\blender\tools\ck
set W=D:\do328_work\v1494b
set X=D:\do328_work\export\_export_v1494b
set S=C:\dev\do328jet\_stage\v1494
if not exist %W% mkdir %W%
if not exist %S% mkdir %S%
echo start > %W%\chain.log
%BL% -b D:\do328_work\ext2\base_b6aa3e18.blend --factory-startup --python %CK%\ext2\fix_hyddoors_r6.py -- save %W%\c1_hyd.blend %W%\c1_hyd.json >> %W%\chain.log 2>&1
%BL% -b %W%\c1_hyd.blend --factory-startup --python %CK%\ext7\fix_flapslot_r3.py -- save %W%\c2_slot.blend %W%\c2_slot.json >> %W%\chain.log 2>&1
%BL% -b %W%\c2_slot.blend --factory-startup --python %CK%\ext3\fix_seals_r1e.py -- save %W%\v1494_candidate.blend noint %W%\c3_seals.json >> %W%\chain.log 2>&1
echo BUILT >> %W%\chain.log
if exist %X% rmdir /S /Q %X%
mkdir %X%
%BL% -b %W%\v1494_candidate.blend --python %CK%\v111\_b_export_alt.py -- %X% %W%\_export_result.json C:\dev\do328jet\blender\msfs_export.py > %W%\log_export.txt 2>&1
%BL% -b %W%\v1494_candidate.blend --factory-startup --python C:\dev\do328jet\_stage\v147\objhash.py -- %S%\objhash_v1494b.json > %W%\log_objhash.txt 2>&1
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
if exist %S%\exp1494b rmdir /S /Q %S%\exp1494b
mkdir %S%\exp1494b
%PY% %CK%\v1451\gltf_sanitize.py %W%\glassfix\DO328JET_Exterior.gltf %S%\exp1494b\DO328JET_Exterior.gltf > %W%\log_san_ext.txt 2>&1
if exist %W%\san_int rmdir /S /Q %W%\san_int
mkdir %W%\san_int
%PY% %CK%\v1451\gltf_sanitize.py %X%\DO328JET_Interior.gltf %W%\san_int\DO328JET_Interior.gltf > %W%\log_san_int.txt 2>&1
%PY% %CK%\lin1\unweld.py %W%\san_int\DO328JET_Interior.gltf %S%\exp1494b\DO328JET_Interior.gltf > %W%\log_unweld.txt 2>&1
echo ALLDONE >> %W%\chain.log
