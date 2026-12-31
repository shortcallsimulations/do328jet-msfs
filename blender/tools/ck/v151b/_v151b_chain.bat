@echo off
rem DO328JET v1.51b candidate: exit handle housing hdl r1 (tools\ck\exitpl\build_hdlhousing_r1.py, handle stays red) built on v1.51 (ea0265b1)
rem = D:\do328_work\exhdl\hdl_r1.blend (84b03ca4) -> export -> exterior post chain + sanitize; interior sanitize + unweld only to prove it is unchanged.
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set PY="C:\Program Files\Blender Foundation\Blender 5.2\5.2\python\bin\python.exe"
set CK=C:\dev\do328jet\blender\tools\ck
set SRC=D:\do328_work\exhdl\hdl_r1.blend
set W=D:\do328_work\v151b
set X=D:\do328_work\export\_export_v151b
set S=C:\dev\do328jet\_stage\v151b
if not exist %W% mkdir %W%
if not exist %S% mkdir %S%
echo start > %W%\chain151b.log
%BL% -b %SRC% --factory-startup --python C:\dev\do328jet\_stage\v147\objhash.py -- %S%\objhash_v151b.json > %W%\log_objhash.txt 2>&1
if exist %X% rmdir /S /Q %X%
mkdir %X%
%BL% -b %SRC% --python %CK%\v111\_b_export_alt.py -- %X% %W%\_export_result_151b.json C:\dev\do328jet\blender\msfs_export.py > %W%\log_export_151b.txt 2>&1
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
if exist %S%\exp151b rmdir /S /Q %S%\exp151b
mkdir %S%\exp151b
%PY% %CK%\v1451\gltf_sanitize.py %W%\glassfix\DO328JET_Exterior.gltf %S%\exp151b\DO328JET_Exterior.gltf > %W%\log_san_ext.txt 2>&1
if exist %W%\san_int rmdir /S /Q %W%\san_int
mkdir %W%\san_int
%PY% %CK%\v1451\gltf_sanitize.py %X%\DO328JET_Interior.gltf %W%\san_int\DO328JET_Interior.gltf > %W%\log_san_int.txt 2>&1
%PY% %CK%\lin1\unweld.py %W%\san_int\DO328JET_Interior.gltf %S%\exp151b\DO328JET_Interior.gltf > %W%\log_unweld.txt 2>&1
echo ALLDONE >> %W%\chain151b.log
echo DONE > %W%\chain151b.done
