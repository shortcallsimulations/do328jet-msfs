@echo off
set B="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set R=C:\dev\do328jet\blender\review\avx_uv\DO328JET_review_avx_uv.blend
set T=C:\dev\do328jet\blender\tools\ck\avx_uv
%B% -b %R% --python %T%\_avx_uv_build.py
%B% -b %R% --python %T%\_avx_uv_rend.py -- C:\dev\do328jet\blender\review\avx_uv\rend
echo CHAIN_DONE
