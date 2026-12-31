import cv2, sys
def gridcrop(path, x0, y0, w, h, sc, out, step=10):
    im = cv2.imread(path); c = im[y0:y0+h, x0:x0+w]
    c = cv2.resize(c, None, fx=sc, fy=sc, interpolation=cv2.INTER_CUBIC)
    for x in range(0, w, step):
        col = (0, 255, 255) if (x0+x) % 50 == 0 else (0, 120, 120)
        cv2.line(c, (x*sc, 0), (x*sc, 6 if (x0+x) % 50 else 14), col, 1)
        if (x0+x) % 50 == 0: cv2.putText(c, str(x0+x), (x*sc+2, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 255, 255), 1)
    for y in range(0, h, step):
        col = (0, 255, 255) if (y0+y) % 50 == 0 else (0, 120, 120)
        cv2.line(c, (0, y*sc), (6 if (y0+y) % 50 else 14, y*sc), col, 1)
        if (y0+y) % 50 == 0: cv2.putText(c, str(y0+y), (16, y*sc+4), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 255, 255), 1)
    cv2.imwrite(out, c)
A = '/mnt/user-data/uploads/DO328 Jet/ultra high qualiry cockpit.jpg'; B = '/mnt/user-data/uploads/DO328 Jet/cockpit main panel.jpg'
if __name__ == '__main__':
    gridcrop(A, 3570, 1250, 200, 200, 3, 'g_A_chrR.png')
    gridcrop(B, 1260, 830, 200, 200, 3, 'g_B_chrL.png')
    gridcrop(B, 2830, 830, 200, 200, 3, 'g_B_chrR.png')
