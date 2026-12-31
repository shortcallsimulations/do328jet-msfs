@echo off
if exist "D:\do328_work\v128\_dump_done.txt" del "D:\do328_work\v128\_dump_done.txt"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "D:\do328_work\blend\DO328JET_Exterior_v128_new.blend" --python "C:\dev\do328jet\blender\tools\ck\v124f7\_dump_eval.py" -- "C:\dev\do328jet\_stage\v128\cand_objs.npz" "CKPT_APost_L,CKPT_APost_R,CKPT_WinSill_L,CKPT_PostFootCap_L,CKPT_GSEnd3_L,CKPT_GSEnd3_R" > "D:\do328_work\v128\log_dump.txt" 2>&1
echo done > "D:\do328_work\v128\_dump_done.txt"
