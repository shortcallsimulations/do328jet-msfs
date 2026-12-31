/* trimask <N> <tris.f32> <ntri> <out_tid.i32>
   tris.f32: per triangle 3 x (u, v) floats in Blender convention (v up) -> pixel x = u N, row = (1 - v) N (PNG rows, top = v 1).
   Out: int32 N x N triangle index (-1 empty).  Pixel centres at (i + 0.5); edges inclusive. */
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
int main(int argc, char **argv) {
    int N = atoi(argv[1]); long nt = atol(argv[3]);
    FILE *f = fopen(argv[2], "rb"); float *T = malloc(sizeof(float) * 6 * nt);
    if (fread(T, sizeof(float), 6 * nt, f) != (size_t)(6 * nt)) { fprintf(stderr, "short read\n"); return 1; } fclose(f);
    size_t NN = (size_t)N * N; int *tid = malloc(NN * sizeof(int));
    for (size_t i = 0; i < NN; i++) tid[i] = -1;
    for (long t = 0; t < nt; t++) {
        float *a = T + 6 * t;
        double ax = a[0] * N, ay = (1 - a[1]) * N, bx = a[2] * N, by = (1 - a[3]) * N, cx = a[4] * N, cy = (1 - a[5]) * N;
        double area = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax);
        if (fabs(area) < 1e-12) continue;
        int x0 = (int)floor(fmin(ax, fmin(bx, cx)) - 0.5), x1 = (int)ceil(fmax(ax, fmax(bx, cx)) - 0.5);
        int y0 = (int)floor(fmin(ay, fmin(by, cy)) - 0.5), y1 = (int)ceil(fmax(ay, fmax(by, cy)) - 0.5);
        if (x0 < 0) x0 = 0; if (y0 < 0) y0 = 0; if (x1 > N - 1) x1 = N - 1; if (y1 > N - 1) y1 = N - 1;
        for (int y = y0; y <= y1; y++) for (int x = x0; x <= x1; x++) {
            double px = x + 0.5, py = y + 0.5;
            double w0 = ((bx - px) * (cy - py) - (by - py) * (cx - px)) / area;
            double w1 = ((cx - px) * (ay - py) - (cy - py) * (ax - px)) / area;
            double w2 = 1.0 - w0 - w1;
            if (w0 < -1e-7 || w1 < -1e-7 || w2 < -1e-7) continue;
            tid[(size_t)y * N + x] = (int)t;
        }
    }
    FILE *o = fopen(argv[4], "wb"); fwrite(tid, sizeof(int), NN, o); fclose(o); return 0;
}
