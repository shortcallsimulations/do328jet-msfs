@echo off
rem Exterior LOD review renders r8 (factory scene; imports the deployed exterior + _stage\lodx\out_r8 LODs; nothing saved)
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set T=C:\dev\do328jet\blender\tools\lodx
set V=C:\dev\do328jet\_stage\lodx\view
set O=C:\dev\do328jet\_stage\lodx\view_r8
if not exist %O% mkdir %O%
if exist %O%\_done.txt del %O%\_done.txt
%BL% -b --factory-startup --python %T%\_lodx_view.py -- %V% %O% %T%\lodx_view_plan_r8.json > %O%\_log.txt 2>&1
echo DONE > %O%\_done.txt
