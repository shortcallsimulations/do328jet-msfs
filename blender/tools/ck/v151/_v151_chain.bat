@echo off
rem DO328JET v1.51 candidate: main 601dd258 (v1.50 + v1.50b) + the approved proposals, in this order:
rem   picto r1 (cabin emergency-equipment pictograms, texture) -> exitpl r1 (Type III exit placards as a texture, both exits)
rem   -> binfwd r2 (RH overhead bin forward section + RH hatch lift 16 mm) -> binfwd trim r1 (= r3: partition device / trim clean-up)
rem = D:\do328_work\v151\v151.blend -> renders (check vs the proposal renders) -> export -> exterior post chain + sanitize; interior sanitize + unweld.
rem Panel3 r2 is NOT included (working state until the side framing is rebuilt).  Nothing is deployed by this chain.
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set PY="C:\Program Files\Blender Foundation\Blender 5.2\5.2\python\bin\python.exe"
set CK=C:\dev\do328jet\blender\tools\ck
set TEX=C:\dev\do328jet\blender\tex
set MAIN=C:\dev\do328jet_model\DO328JET_Exterior.blend
set W=D:\do328_work\v151
set X=D:\do328_work\export\_export_v151
set S=C:\dev\do328jet\_stage\v151
if not exist %W% mkdir %W%
if not exist %S% mkdir %S%
echo start > %W%\chain151.log
%BL% -b %MAIN% --factory-startup --python %CK%\picto\picto_build_r1.py -- save %W%\v151_a.blend %W%\v151_a_picto.json %TEX%\DO328_CAB_PICTO_ALBD.PNG > %W%\log_a_picto.txt 2>&1
if not exist %W%\v151_a.blend goto fail
%BL% -b %W%\v151_a.blend --factory-startup --python %CK%\exitpl\exitpl_build_r1.py -- save %W%\v151_b.blend %W%\v151_b_exitpl.json %TEX%\DO328_EXIT_PL_ALBD.PNG > %W%\log_b_exitpl.txt 2>&1
if not exist %W%\v151_b.blend goto fail
%BL% -b %W%\v151_b.blend --factory-startup --python %CK%\binfwd\build_binfwd_r2.py -- save %W%\v151_c.blend %W%\v151_c_binfwd.json > %W%\log_c_binfwd.txt 2>&1
if not exist %W%\v151_c.blend goto fail
%BL% -b %W%\v151_c.blend --factory-startup --python %CK%\binfwd\fix_binfwd_trim_r1.py -- save %W%\v151.blend %W%\v151_d_trim.json > %W%\log_d_trim.txt 2>&1
if not exist %W%\v151.blend goto fail
echo built >> %W%\chain151.log
%BL% -b %W%\v151.blend --factory-startup --python C:\dev\do328jet\_stage\v147\objhash.py -- %S%\objhash_v151.json > %W%\log_objhash_151.txt 2>&1
%BL% -b %W%\v151.blend --factory-startup --python %CK%\ext2\texset_view_r5f.py -- D:\do328_work\v1494b\maps %S%\rend v151 %CK%\binfwd\views_binfwd.json ent21_right,binfwd_under,binfwd_aisle own_int_cablong_cablight_simamb > %W%\log_r_bins.txt 2>&1
%BL% -b %W%\v151.blend --factory-startup --python %CK%\ext2\texset_view_r5f.py -- D:\do328_work\v1494b\maps %S%\rend v151 %CK%\picto\views_picto.json all own_int_cablong_cablight_simamb > %W%\log_r_picto.txt 2>&1
%BL% -b %W%\v151.blend --factory-startup --python %CK%\ext2\texset_view_r5f.py -- D:\do328_work\v1494b\maps %S%\rend v151 %CK%\exitpl\views_exitpl.json all own_int_cablong_cablight_simamb > %W%\log_r_exitpl.txt 2>&1
echo rendered >> %W%\chain151.log
if exist %X% rmdir /S /Q %X%
mkdir %X%
%BL% -b %W%\v151.blend --python %CK%\v111\_b_export_alt.py -- %X% %W%\_export_result_151.json C:\dev\do328jet\blender\msfs_export.py > %W%\log_export_151.txt 2>&1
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
if exist %S%\exp151 rmdir /S /Q %S%\exp151
mkdir %S%\exp151
%PY% %CK%\v1451\gltf_sanitize.py %W%\glassfix\DO328JET_Exterior.gltf %S%\exp151\DO328JET_Exterior.gltf > %W%\log_san_ext.txt 2>&1
if exist %W%\san_int rmdir /S /Q %W%\san_int
mkdir %W%\san_int
%PY% %CK%\v1451\gltf_sanitize.py %X%\DO328JET_Interior.gltf %W%\san_int\DO328JET_Interior.gltf > %W%\log_san_int.txt 2>&1
%PY% %CK%\lin1\unweld.py %W%\san_int\DO328JET_Interior.gltf %S%\exp151\DO328JET_Interior.gltf > %W%\log_unweld.txt 2>&1
echo ALLDONE >> %W%\chain151.log
goto end
:fail
echo FAIL >> %W%\chain151.log
:end
echo DONE > %W%\chain151.done
