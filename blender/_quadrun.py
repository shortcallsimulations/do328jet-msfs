# DO328JET v0.40: build_pedestal.py then _quadchk.py in one timer run (exec via _genrun.make)
SCR = r"C:\dev\do328jet\blender"
g = {'__name__': '__main__'}; exec(open(SCR+'\\build_pedestal.py', encoding='utf-8').read(), g); rb = g.get('result') or {}
g2 = {'__name__': '__main__'}; exec(open(SCR+'\\_quadchk.py', encoding='utf-8').read(), g2)
result = {'build_overlaps': rb.get('overlaps'), 'build_t': rb.get('t'), 'chk': g2.get('result')}
