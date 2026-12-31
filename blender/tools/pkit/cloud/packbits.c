/* PackBits (PSD RLE) encoder for planar 8-bit rows.
   packbits <in.raw> <W> <H> <out.rle> <out.cnt>   in = H rows x W bytes; out.cnt = H big-endian uint16 row byte counts */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static int enc_row(const unsigned char *s, int n, unsigned char *o) {
    int i = 0, k = 0;
    while (i < n) {
        int r = 1;
        while (i + r < n && r < 128 && s[i + r] == s[i]) r++;
        if (r >= 3) { o[k++] = (unsigned char)(257 - r); o[k++] = s[i]; i += r; continue; }
        int j = i, lit = 0;
        while (j < n && lit < 128) {
            int rr = 1;
            while (j + rr < n && rr < 3 && s[j + rr] == s[j]) rr++;
            if (rr >= 3) break;
            j++; lit++;
        }
        o[k++] = (unsigned char)(lit - 1); memcpy(o + k, s + i, lit); k += lit; i += lit;
    }
    return k;
}
int main(int argc, char **argv) {
    if (argc < 6) { fprintf(stderr, "usage\n"); return 1; }
    int W = atoi(argv[2]), H = atoi(argv[3]);
    FILE *fi = fopen(argv[1], "rb"), *fo = fopen(argv[4], "wb"), *fc = fopen(argv[5], "wb");
    unsigned char *row = malloc(W), *out = malloc(W + W / 128 + 16);
    for (int y = 0; y < H; y++) {
        if (fread(row, 1, W, fi) != (size_t)W) { fprintf(stderr, "short read\n"); return 2; }
        int k = enc_row(row, W, out);
        unsigned char c[2] = { (unsigned char)(k >> 8), (unsigned char)(k & 255) };
        fwrite(c, 1, 2, fc); fwrite(out, 1, k, fo);
    }
    fclose(fi); fclose(fo); fclose(fc); return 0;
}
