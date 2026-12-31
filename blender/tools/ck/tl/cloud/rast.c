/* Test livery step 2: UV-space rasteriser.  rast <N> <tris.f32> <ntri> <out prefix>
   tris.f32: per triangle 3 x (u, v, px, py, pz, nx, ny, nz) floats, u / v in glTF convention (v down) -> pixel (u N, v N).
   Out: <prefix>_pos.f32 (N N 3), _nrm.f32 (N N 3), _tid.i32 (N N, -1 = empty), _cfl.u8 (N N: 1 = another triangle at a different
   place (> 3 cm) maps to this texel). Pixel centres at (i + 0.5); edges inclusive. */
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include <string.h>
int main(int argc, char **argv) {
    int N = atoi(argv[1]); long nt = atol(argv[3]);
    FILE *f = fopen(argv[2], "rb"); float *T = malloc(sizeof(float) * 24 * nt);
    if (fread(T, sizeof(float), 24 * nt, f) != (size_t)(24 * nt)) { fprintf(stderr, "short read\n"); return 1; } fclose(f);
    size_t NN = (size_t)N * N;
    float *pos = calloc(NN * 3, sizeof(float)), *nrm = calloc(NN * 3, sizeof(float));
    int *tid = malloc(NN * sizeof(int)); unsigned char *cfl = calloc(NN, 1);
    for (size_t i = 0; i < NN; i++) tid[i] = -1;
    for (long t = 0; t < nt; t++) {
        float *a = T + 24 * t, *b = a + 8, *c = a + 16;
        double ax = a[0] * N, ay = a[1] * N, bx = b[0] * N, by = b[1] * N, cx = c[0] * N, cy = c[1] * N;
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
            size_t k = (size_t)y * N + x; float P[3], Nn[3];
            for (int q = 0; q < 3; q++) { P[q] = w0 * a[2 + q] + w1 * b[2 + q] + w2 * c[2 + q]; Nn[q] = w0 * a[5 + q] + w1 * b[5 + q] + w2 * c[5 + q]; }
            if (tid[k] >= 0) {
                double d = 0; for (int q = 0; q < 3; q++) d += (P[q] - pos[3 * k + q]) * (P[q] - pos[3 * k + q]);
                if (d > 0.03 * 0.03) cfl[k] = 1;
            }
            tid[k] = (int)t; for (int q = 0; q < 3; q++) { pos[3 * k + q] = P[q]; nrm[3 * k + q] = Nn[q]; }
        }
    }
    char fn[1024]; FILE *o;
    sprintf(fn, "%s_pos.f32", argv[4]); o = fopen(fn, "wb"); fwrite(pos, sizeof(float), NN * 3, o); fclose(o);
    sprintf(fn, "%s_nrm.f32", argv[4]); o = fopen(fn, "wb"); fwrite(nrm, sizeof(float), NN * 3, o); fclose(o);
    sprintf(fn, "%s_tid.i32", argv[4]); o = fopen(fn, "wb"); fwrite(tid, sizeof(int), NN, o); fclose(o);
    sprintf(fn, "%s_cfl.u8", argv[4]); o = fopen(fn, "wb"); fwrite(cfl, 1, NN, o); fclose(o);
    return 0;
}
