@echo off
rem DO328JET CONTROLS candidate (2026-11-25, the author: "Go for all three"): ctl_r1b.blend = main dc9f0945 + ctl_build.py r1b (pedal pads / rolls /
rem hubs rebuilt, UV_TEX + tex_set_uv for the 16 CONTROLS objects).  Export with msfs_export_p5c.py (= p5y + M_TEX_CONTROLS) + texsets_r4c.json;
rem INTERIOR post steps (sanitize, unweld) -> _stage\ctl\x\int.  The raw exterior is compared by content with the R2 raw export (E0): the set
rem is interior-only, so the exterior must not change.  Interior compared by content with the deployed one (x5\int da721d69).
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set PY="C:\Program Files\Blender Foundation\Blender 5.2\5.2\python\bin\python.exe"
set CK=C:\dev\do328jet\blender\tools\ck
set C=C:\dev\do328jet\_stage\ctl
set MAIN=D:\do328_work\ctl\ctl_r1b.blend
set W=D:\do328_work\ctl\chain
set X=D:\do328_work\export\_export_ctl
set S=%C%\x
set DO328_TEXSETS_JSON=%C%\texsets_r4c.json
if not exist %W% mkdir %W%
if not exist %S% mkdir %S%
if exist %W%\chain.done del %W%\chain.done
echo start > %W%\chain.log
if exist %X% rmdir /S /Q %X%
mkdir %X%
%BL% -b %MAIN% --python %CK%\v111\_b_export_alt.py -- %X% %W%\_export_result.json %C%\exp\msfs_export_p5c.py > %W%\log_export.txt 2>&1
if not exist %X%\DO328JET_Exterior.gltf goto fail
if not exist %X%\DO328JET_Interior.gltf goto fail
echo exported >> %W%\chain.log
%PY% %C%\gltf_semdiff.py C:\dev\do328jet\_stage\ftb\x5\E0\DO328JET_Exterior.gltf %X%\DO328JET_Exterior.gltf %W%\semdiff_ext_raw.json > %W%\log_sd_ext.txt 2>&1
if exist %W%\san_int rmdir /S /Q %W%\san_int
mkdir %W%\san_int
%PY% %CK%\v1451\gltf_sanitize.py %X%\DO328JET_Interior.gltf %W%\san_int\DO328JET_Interior.gltf > %W%\log_san_int.txt 2>&1
if exist %S%\int rmdir /S /Q %S%\int
mkdir %S%\int
%PY% %CK%\lin1\unweld.py %W%\san_int\DO328JET_Interior.gltf %S%\int\DO328JET_Interior.gltf > %W%\log_unweld.txt 2>&1
if not exist %S%\int\DO328JET_Interior.gltf goto fail
%PY% %C%\gltf_semdiff.py C:\dev\do328jet\_stage\ftb\x5\int\DO328JET_Interior.gltf %S%\int\DO328JET_Interior.gltf %W%\semdiff_int.json > %W%\log_sd_int.txt 2>&1
echo ALLDONE >> %W%\chain.log
goto end
:fail
echo FAIL >> %W%\chain.log
:end
echo DONE > %W%\chain.done
