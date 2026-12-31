import cv2, sys, numpy as np
src, x0, y0, x1, y1, sc, step, out = sys.argv[1], *map(int, sys.argv[2:6]), float(sys.argv[6]), int(sys.argv[7]), sys.argv[8]
im = cv2.imread(src)
c = im[y0:y1, x0:x1]
c = cv2.resize(c, None, fx=sc, fy=sc, interpolation=cv2.INTER_CUBIC)
for gx in range((x0//step+1)*step, x1, step):
    X = int((gx-x0)*sc); cv2.line(c, (X,0), (X,c.shape[0]), (0,255,255) if gx%(step*5)==0 else (0,180,0), 1)
    cv2.putText(c, str(gx), (X+2, 12), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0,0,255), 1)
for gy in range((y0//step+1)*step, y1, step):
    Y = int((gy-y0)*sc); cv2.line(c, (0,Y), (c.shape[1],Y), (0,255,255) if gy%(step*5)==0 else (0,180,0), 1)
    cv2.putText(c, str(gy), (2, Y-2), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0,0,255), 1)
cv2.imwrite(out, c)
