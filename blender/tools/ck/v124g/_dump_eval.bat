@echo off
if exist "D:\do328_work\v124g\_dump_done.txt" del "D:\do328_work\v124g\_dump_done.txt"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "D:\do328_work\blend\DO328JET_Exterior_v124g_new.blend" --python "C:\dev\do328jet\blender\tools\ck\v124f7\_dump_eval.py" -- "C:\dev\do328jet\_stage\v124g\cand_objs.npz" "CKPT_Glareshield,CKPT_GSEnd3_L,CKPT_GSEnd3_R,CKPT_GSCloseout_L,CKPT_GSCloseout_R,CKPT_WSFrame_L" > "D:\do328_work\v124g\log_dump.txt" 2>&1
echo done > "D:\do328_work\v124g\_dump_done.txt"
