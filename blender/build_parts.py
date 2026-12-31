# DO328JET - superseded (v8, 2026-10-05): the empennage is now built by build_emp.py (fin, rudder + tabs, HT, elevators
# + tabs, dorsal fin, ventral strakes from the Flight Controls GA vector views).  This stub just runs build_emp.py so
# the old pipeline order still works.
SCR = r"C:\dev\do328jet\blender"
_g = {'__name__': '__main__'}
exec(open(SCR+r"\build_emp.py", encoding="utf-8").read(), _g)
result = _g.get('result', {"ok": True})
