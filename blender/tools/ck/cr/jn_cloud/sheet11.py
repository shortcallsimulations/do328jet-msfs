import sys; sys.path.insert(0, '/home/claude/do328/cr/jn')
import sheet as SH
T = ['jn6', 'jn11']; C = ['photo', 'previous proposal', 'new proposal (flat bottom, nose unchanged)']
rowsL = [('gsf', [0, 430, 820, 830], T, 'gs_front photo - LH'), ('blue', [15, 225, 440, 430], T, 'blue cockpit photo - LH'),
         ('lg', [0, 330, 650, 640], T, 'light-grey cockpit photo - LH'), ('uhq', [300, 450, 1300, 1000], T, 'tan cockpit photo - LH'),
         ('capt', [150, 100, 400, 225], T, 'captain side (your trace photo) - LH'), ('p14', [0, 430, 330, 600], T, 'straight-on panel photo - LH')]
rowsR = [('gsf', [1756, 430, 2576, 830], T, 'gs_front photo - RH'), ('blue', [790, 225, 1206, 430], T, 'blue cockpit photo - RH'),
         ('lg', [1654, 330, 2304, 640], T, 'light-grey cockpit photo - RH'), ('p14', [1170, 430, 1500, 600], T, 'straight-on panel photo - RH')]
SH.sheet(rowsL, C, '/mnt/user-data/outputs/cr_review/jn11_junction_LH.jpg', w=520,
         title='Glareshield / A-post junction LH - photo | previous proposal | new proposal (review build, nothing applied)')
SH.sheet(rowsR, C, '/mnt/user-data/outputs/cr_review/jn11_junction_RH.jpg', w=520,
         title='Glareshield / A-post junction RH - photo | previous proposal | new proposal (review build, nothing applied)')
