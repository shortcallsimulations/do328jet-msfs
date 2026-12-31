@echo off
cd /d D:\do328_work\build\proj_lin
echo START %DATE% %TIME% > "%~1"
"C:\MSFS 2024 SDK\Tools\bin\fspackagetool.exe" "D:\do328_work\build\proj_lin\DO328-Jet.xml" -nopause -outputdir "D:\do328_work\build\proj_lin" -tempdir "D:\do328_work\build\proj_lin\_PackageInt" >> "%~1" 2>&1
echo EXIT %ERRORLEVEL% %DATE% %TIME% >> "%~1"
