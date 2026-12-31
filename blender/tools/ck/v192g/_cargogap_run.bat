@echo off
rem DO328JET cargo door opening gap scan (s3 squawk 3a): read-only ray scan of the main (never saved).
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set T=C:\dev\do328jet\blender\tools\ck\v192g
set MAIN=C:\dev\do328jet_model\DO328JET_Exterior.blend
set W=D:\do328_work\cargogap1
if not exist %W% mkdir %W%
if exist %W%\run.done del %W%\run.done
%BL% -b %MAIN% --python %T%\cargo_gap_scan.py -- %W%\scan.npz %W%\scan.json > %W%\log_scan.txt 2>&1
copy /Y %W%\scan.npz C:\dev\do328jet\_stage\cargogap\scan.npz > nul
copy /Y %W%\scan.json C:\dev\do328jet\_stage\cargogap\scan.json > nul
echo OK > %W%\run.done
