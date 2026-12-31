@echo off
set B="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set R=C:\dev\do328jet\blender\review\stby_uv\DO328JET_review_stby_uv.blend
set T=C:\dev\do328jet\blender\tools\ck\stby_uv
%B% -b %R% --python %T%\_stby_uv_build.py > %T%\_stby_uv_build.log 2>&1
%B% -b %R% --python %T%\_stby_uv_rend.py -- C:\dev\do328jet\blender\review\stby_uv\rend > %T%\_stby_uv_rend.log 2>&1
echo CHAIN_DONE > %T%\_stby_uv_chain.done
