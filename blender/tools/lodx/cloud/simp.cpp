// DO328JET exterior LODs - edge-collapse mesh simplifier (quadric error, collapse onto existing vertices so every vertex
// attribute - UVs, normals, skin joints / weights - stays exact; attribute seams are kept and only collapse along themselves).
// Written for the LOD builder (no mesh libraries reachable from the cloud workspace).  The method follows the well-known
// "attribute-seam aware" simplifier design: vertex kinds Manifold / Border / Seam / Locked, face quadrics plus border / seam
// edge quadrics, error-ranked collapses in passes, triangle-flip rejection.
// Build: g++ -O2 -shared -fPIC -o libsimp.so simp.cpp
#include <cmath>
#include <cstring>
#include <vector>
#include <algorithm>
#include <cfloat>
#include <cstdint>

namespace {

enum Kind { K_Manifold = 0, K_Border = 1, K_Seam = 2, K_Complex = 3, K_Locked = 4 };
const unsigned char kCanCollapse[5][5] = {
    {1, 1, 1, 1, 1},
    {0, 1, 0, 0, 0},
    {0, 0, 1, 0, 0},
    {0, 0, 0, 0, 0},
    {0, 0, 0, 0, 0},
};
const unsigned char kHasOpposite[5][5] = {
    {1, 1, 1, 0, 1},
    {1, 0, 1, 0, 0},
    {1, 1, 1, 0, 1},
    {0, 0, 0, 0, 0},
    {1, 0, 1, 0, 0},
};

struct V3 { double x, y, z; };
static inline V3 sub(const V3& a, const V3& b) { return {a.x - b.x, a.y - b.y, a.z - b.z}; }
static inline V3 cross(const V3& a, const V3& b) { return {a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x}; }
static inline double dot(const V3& a, const V3& b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
static inline double normalize(V3& v) { double l = std::sqrt(dot(v, v)); if (l > 0) { v.x /= l; v.y /= l; v.z /= l; } return l; }

struct Q { double a00, a11, a22, a10, a20, a21, b0, b1, b2, c, w; };
static inline void qadd(Q& r, const Q& q) {
    r.a00 += q.a00; r.a11 += q.a11; r.a22 += q.a22; r.a10 += q.a10; r.a20 += q.a20; r.a21 += q.a21;
    r.b0 += q.b0; r.b1 += q.b1; r.b2 += q.b2; r.c += q.c; r.w += q.w;
}
static inline void qplane(Q& q, double a, double b, double c, double d, double w) {
    q.a00 = w * a * a; q.a11 = w * b * b; q.a22 = w * c * c; q.a10 = w * b * a; q.a20 = w * c * a; q.a21 = w * c * b;
    q.b0 = w * a * d; q.b1 = w * b * d; q.b2 = w * c * d; q.c = w * d * d; q.w = w;
}
static inline double qerror(const Q& q, const V3& v) {
    double rx = q.b0, ry = q.b1, rz = q.b2;
    rx += q.a10 * v.y; ry += q.a21 * v.z; rz += q.a20 * v.x;
    rx *= 2; ry *= 2; rz *= 2;
    rx += q.a00 * v.x; ry += q.a11 * v.y; rz += q.a22 * v.z;
    double r = q.c; r += rx * v.x; r += ry * v.y; r += rz * v.z;
    double s = q.w > 0 ? 1.0 / q.w : 1.0;
    return std::fabs(r) * s;
}

struct Adj {  // half-edge adjacency: per vertex, list of (next, prev) of each triangle corner at that vertex
    std::vector<unsigned> off, cnt; std::vector<unsigned> nxt, prv, tri;
    void build(const unsigned* idx, size_t nidx, size_t nv, const unsigned* remap) {
        cnt.assign(nv, 0); off.assign(nv + 1, 0);
        for (size_t i = 0; i < nidx; ++i) cnt[remap ? remap[idx[i]] : idx[i]]++;
        for (size_t i = 0; i < nv; ++i) off[i + 1] = off[i] + cnt[i];
        nxt.assign(nidx, 0); prv.assign(nidx, 0); tri.assign(nidx, 0);
        std::vector<unsigned> fill(off.begin(), off.end() - 1);
        for (size_t t = 0; t < nidx; t += 3) {
            unsigned a = idx[t], b = idx[t + 1], c = idx[t + 2];
            if (remap) { a = remap[a]; b = remap[b]; c = remap[c]; }
            nxt[fill[a]] = b; prv[fill[a]] = c; tri[fill[a]] = (unsigned)(t / 3); fill[a]++;
            nxt[fill[b]] = c; prv[fill[b]] = a; tri[fill[b]] = (unsigned)(t / 3); fill[b]++;
            nxt[fill[c]] = a; prv[fill[c]] = b; tri[fill[c]] = (unsigned)(t / 3); fill[c]++;
        }
    }
    bool has(unsigned a, unsigned b) const {
        for (unsigned k = off[a]; k < off[a + 1]; ++k) if (nxt[k] == b) return true;
        return false;
    }
};

struct Collapse { unsigned v0, v1; int bidi; double err; };

static double g_cos_limit = -2.0;
static double g_crease_cos = -2.0;
static const unsigned* g_tri_group = nullptr;   // optional per-triangle group (UV island): edges between groups get seam quadrics
static double g_group_weight = 10.0;
static double g_anchor_k = 0.0;
static bool g_lock_border = false;
static double g_border_amp = 1.0;   // border edge quadrics count this many times in the error (not in the weight): borders deviate ~1/sqrt(amp) as much   // open boundaries (door / hatch cut-outs, part edges) keep every vertex   // >0: a vertex may leave a group (UV island) only within anchor_k * max_err of that group's original vertices   // edges sharper than acos(g_crease_cos) get crease quadrics   // reject collapses that turn a triangle normal by more than acos(g_cos_limit)
static bool tri_flip(const V3& a, const V3& b, const V3& c, const V3& d) {
    V3 eb = sub(b, a), ec = sub(c, a), ed = sub(d, a);
    V3 nbc = cross(eb, ec), nbd = cross(eb, ed);
    double dd = dot(nbc, nbd);
    if (dd <= 0) return true;
    if (g_cos_limit > -1.5) {
        double l = std::sqrt(dot(nbc, nbc) * dot(nbd, nbd));
        if (l > 0 && dd < g_cos_limit * l) return true;
    }
    return false;
}

}  // namespace

extern "C" {

void set_groups(const unsigned* g, float weight) { g_tri_group = g; g_group_weight = weight; }
void set_anchor(float k) { g_anchor_k = k; }
void set_lock_border(int on) { g_lock_border = on != 0; }
void set_border_amp(float a) { g_border_amp = a; }
void set_crease(float degrees) { g_crease_cos = degrees > 0 ? std::cos(degrees * 3.14159265358979 / 180.0) : -2.0; }
void set_normal_limit(float degrees) { g_cos_limit = degrees > 0 ? std::cos(degrees * 3.14159265358979 / 180.0) : -2.0; }

// pos: nv*3 floats.  idx: nidx (multiple of 3).  Writes the simplified index list to out (capacity nidx); returns its length.
// target_nidx: stop when reached.  max_err: absolute distance limit (metres).  *out_err: largest collapse error (metres).
// stats (may be null): [0] manifold [1] border [2] seam [3] locked vertex counts, [4] passes
size_t simplify(const float* posf, size_t nv, const unsigned* idx_in, size_t nidx, size_t target_nidx, float max_err,
                unsigned* out, float* out_err, unsigned* stats, unsigned* out_src) {
    std::vector<V3> P(nv);
    for (size_t i = 0; i < nv; ++i) P[i] = {posf[3 * i], posf[3 * i + 1], posf[3 * i + 2]};
    std::vector<unsigned> I(idx_in, idx_in + nidx);
    std::vector<unsigned> TS(nidx / 3);
    for (size_t t = 0; t < nidx / 3; ++t) TS[t] = (unsigned)t;
    // ---- position remap + wedges (exact float equality, like a glTF export's split vertices)
    std::vector<unsigned> remap(nv), wedge(nv);
    {
        std::vector<unsigned> order(nv);
        for (size_t i = 0; i < nv; ++i) order[i] = (unsigned)i;
        std::sort(order.begin(), order.end(), [&](unsigned a, unsigned b) {
            if (posf[3 * a] != posf[3 * b]) return posf[3 * a] < posf[3 * b];
            if (posf[3 * a + 1] != posf[3 * b + 1]) return posf[3 * a + 1] < posf[3 * b + 1];
            if (posf[3 * a + 2] != posf[3 * b + 2]) return posf[3 * a + 2] < posf[3 * b + 2];
            return a < b;
        });
        size_t s = 0;
        while (s < nv) {
            size_t e = s + 1;
            while (e < nv && std::memcmp(posf + 3 * order[e], posf + 3 * order[s], 12) == 0) ++e;
            unsigned canon = order[s];
            for (size_t k = s; k < e; ++k) { remap[order[k]] = canon; wedge[order[k]] = order[k + 1 < e ? k + 1 : s]; }
            s = e;
        }
    }
    // ---- classify
    Adj adj; adj.build(I.data(), nidx, nv, nullptr);
    std::vector<unsigned> loop(nv, ~0u), loopback(nv, ~0u);
    for (size_t v = 0; v < nv; ++v)
        for (unsigned k = adj.off[v]; k < adj.off[v + 1]; ++k) {
            unsigned t = adj.nxt[k];
            if (!adj.has(t, (unsigned)v)) {
                loopback[t] = (loopback[t] == ~0u) ? (unsigned)v : t;
                loop[v] = (loop[v] == ~0u) ? t : (unsigned)v;
            }
        }
    std::vector<unsigned char> kind(nv, K_Locked);
    for (size_t i = 0; i < nv; ++i) {
        if (remap[i] != i) continue;
        unsigned ui = (unsigned)i;
        if (wedge[i] == i) {
            unsigned oi = loopback[i], oo = loop[i];
            if (oi == ~0u && oo == ~0u) kind[i] = K_Manifold;
            else if (oi != ui && oo != ui && oi != ~0u && oo != ~0u) kind[i] = K_Border;
            else kind[i] = K_Locked;
        } else if (wedge[wedge[i]] == i) {
            unsigned w = wedge[i];
            unsigned iv = loopback[i], ov = loop[i], iw = loopback[w], ow = loop[w];
            if (iv != ~0u && iv != ui && ov != ~0u && ov != ui && iw != ~0u && iw != w && ow != ~0u && ow != w &&
                remap[iv] == remap[ow] && remap[ov] == remap[iw])
                kind[i] = K_Seam;
            else kind[i] = K_Locked;
        } else kind[i] = K_Locked;
    }
    for (size_t i = 0; i < nv; ++i) kind[i] = kind[remap[i]];
    if (g_lock_border) for (size_t i = 0; i < nv; ++i) if (kind[i] == K_Border) kind[i] = K_Locked;
    if (stats) {
        unsigned c[5] = {0, 0, 0, 0, 0};
        for (size_t i = 0; i < nv; ++i) c[kind[i]]++;
        stats[0] = c[0]; stats[1] = c[1]; stats[2] = c[2]; stats[3] = c[4] + c[3]; stats[4] = 0;
    }
    // ---- quadrics (per position)
    std::vector<Q> qv(nv);
    std::memset(qv.data(), 0, sizeof(Q) * nv);
    for (size_t t = 0; t < nidx; t += 3) {
        unsigned a = I[t], b = I[t + 1], c = I[t + 2];
        V3 n = cross(sub(P[b], P[a]), sub(P[c], P[a]));
        double area = normalize(n);
        Q q; qplane(q, n.x, n.y, n.z, -dot(n, P[a]), area);
        qadd(qv[remap[a]], q); qadd(qv[remap[b]], q); qadd(qv[remap[c]], q);
    }
    for (size_t t = 0; t < nidx; t += 3)
        for (int e = 0; e < 3; ++e) {
            unsigned i0 = I[t + e], i1 = I[t + (e + 1) % 3], i2 = I[t + (e + 2) % 3];
            int k0 = kind[i0], k1 = kind[i1];
            bool b0 = (k0 == K_Border || k0 == K_Seam), b1 = (k1 == K_Border || k1 == K_Seam);
            if (!b0 && !b1) continue;
            if (b0 && loop[i0] != i1) continue;
            if (b1 && loopback[i1] != i0) continue;
            if (kHasOpposite[k0][k1] && remap[i1] > remap[i0]) continue;
            bool isb = (k0 == K_Border || k1 == K_Border);
            double wgt = isb ? 10.0 : 1.0;
            V3 p10 = sub(P[i1], P[i0]); double len = normalize(p10);
            V3 p20 = sub(P[i2], P[i0]); double pr = dot(p20, p10);
            V3 perp = {p20.x - p10.x * pr, p20.y - p10.y * pr, p20.z - p10.z * pr}; normalize(perp);
            Q q; qplane(q, perp.x, perp.y, perp.z, -dot(perp, P[i0]), len * wgt);
            if (isb && g_border_amp != 1.0) {
                double a = g_border_amp; q.a00 *= a; q.a11 *= a; q.a22 *= a; q.a10 *= a; q.a20 *= a; q.a21 *= a; q.b0 *= a; q.b1 *= a; q.b2 *= a; q.c *= a;
            }
            qadd(qv[remap[i0]], q); qadd(qv[remap[i1]], q);
        }
    // ---- crease quadrics (sharp edges inside the mesh, e.g. hard edges of a welded mesh)
    if (g_crease_cos > -1.5 || g_tri_group) {
        Adj pa; pa.build(I.data(), nidx, nv, remap.data());
        for (size_t t = 0; t < nidx; t += 3)
            for (int e = 0; e < 3; ++e) {
                unsigned i0 = I[t + e], i1 = I[t + (e + 1) % 3], i2 = I[t + (e + 2) % 3];
                unsigned r0 = remap[i0], r1 = remap[i1];
                // the other face on this edge (position level): a corner at r1 whose next is r0
                unsigned o = ~0u;
                for (unsigned k = pa.off[r1]; k < pa.off[r1 + 1]; ++k) if (pa.nxt[k] == r0) { o = pa.prv[k]; break; }
                if (o == ~0u) continue;
                bool grp = false;
                if (g_tri_group) {   // find the other triangle and compare groups
                    for (unsigned k = pa.off[r1]; k < pa.off[r1 + 1]; ++k) if (pa.nxt[k] == r0) { grp = g_tri_group[pa.tri[k]] != g_tri_group[t / 3]; break; }
                }
                V3 n1 = cross(sub(P[i1], P[i0]), sub(P[i2], P[i0])); normalize(n1);
                V3 n2 = cross(sub(P[r0], P[r1]), sub(P[o], P[r1])); normalize(n2);
                if (!grp && !(g_crease_cos > -1.5 && dot(n1, n2) <= g_crease_cos)) continue;
                V3 p10 = sub(P[i1], P[i0]); double len = normalize(p10);
                V3 p20 = sub(P[i2], P[i0]); double pr = dot(p20, p10);
                V3 perp = {p20.x - p10.x * pr, p20.y - p10.y * pr, p20.z - p10.z * pr}; normalize(perp);
                Q q; qplane(q, perp.x, perp.y, perp.z, -dot(perp, P[i0]), len * (grp ? g_group_weight : 10.0));
                qadd(qv[r0], q); qadd(qv[r1], q);
            }
    }
    // ---- per-position group sets with anchors (original position of a vertex of that group)
    std::vector<std::vector<std::pair<unsigned, unsigned>>> gs;
    bool use_anchor = g_tri_group && g_anchor_k > 0;
    if (use_anchor) {
        gs.resize(nv);
        for (size_t t = 0; t < nidx; t += 3) {
            unsigned g = g_tri_group[t / 3];
            for (int c = 0; c < 3; ++c) {
                unsigned r = remap[I[t + c]]; bool f = false;
                for (auto& e : gs[r]) if (e.first == g) { f = true; break; }
                if (!f) gs[r].push_back({g, r});
            }
        }
    }
    double alim2 = g_anchor_k * max_err; alim2 *= alim2;
    // ---- passes
    double lim2 = (double)max_err * max_err, worst = 0;
    size_t count = nidx; unsigned passes = 0;
    std::vector<unsigned> cremap(nv); std::vector<unsigned char> locked(nv);
    std::vector<Collapse> cs; std::vector<unsigned> order;
    while (count > target_nidx) {
        Adj ra; ra.build(I.data(), count, nv, remap.data());
        cs.clear();
        for (size_t t = 0; t < count; t += 3)
            for (int e = 0; e < 3; ++e) {
                unsigned i0 = I[t + e], i1 = I[t + (e + 1) % 3];
                if (remap[i0] == remap[i1]) continue;
                int k0 = kind[i0], k1 = kind[i1];
                if (!(kCanCollapse[k0][k1] | kCanCollapse[k1][k0])) continue;
                if (kHasOpposite[k0][k1] && remap[i1] > remap[i0]) continue;
                if (k0 == k1 && (k0 == K_Border || k0 == K_Seam) && loop[i0] != i1) continue;
                if (kCanCollapse[k0][k1] & kCanCollapse[k1][k0]) cs.push_back({i0, i1, 1, 0});
                else if (kCanCollapse[k0][k1]) cs.push_back({i0, i1, 0, 0});
                else cs.push_back({i1, i0, 0, 0});
            }
        if (cs.empty()) break;
        for (auto& c : cs) {
            unsigned i0 = c.v0, i1 = c.v1, j0 = c.bidi ? i1 : i0, j1 = c.bidi ? i0 : i1;
            double ei = qerror(qv[remap[i0]], P[i1]), ej = qerror(qv[remap[j0]], P[j1]);
            if (ei <= ej) { c.err = ei; } else { c.v0 = j0; c.v1 = j1; c.err = ej; }
        }
        order.resize(cs.size());
        for (size_t k = 0; k < cs.size(); ++k) order[k] = (unsigned)k;
        std::sort(order.begin(), order.end(), [&](unsigned a, unsigned b) { return cs[a].err < cs[b].err; });
        for (size_t i = 0; i < nv; ++i) cremap[i] = (unsigned)i;
        std::fill(locked.begin(), locked.end(), 0);
        size_t tri_goal = (count - target_nidx) / 3, tri_done = 0, edge_goal = tri_goal / 2, edges = 0;
        for (size_t oi = 0; oi < order.size(); ++oi) {
            const Collapse& c = cs[order[oi]];
            if (c.err > lim2) break;
            if (tri_done >= tri_goal) break;
            double err_goal = edge_goal < order.size() ? 1.5 * cs[order[edge_goal]].err : DBL_MAX;
            if (c.err > err_goal && tri_done > tri_goal / 6) break;
            unsigned i0 = c.v0, i1 = c.v1, r0 = remap[i0], r1 = remap[i1];
            if (locked[r0] | locked[r1]) continue;
            // flips around r0 (position-level adjacency)
            bool flip = false;
            for (unsigned k = ra.off[r0]; k < ra.off[r0 + 1] && !flip; ++k) {
                unsigned a = cremap[ra.nxt[k]], b = cremap[ra.prv[k]];
                if (remap[a] == r1 || remap[b] == r1 || remap[a] == remap[b]) continue;
                if (tri_flip(P[a], P[b], P[r0], P[r1])) flip = true;
            }
            if (flip) { edge_goal++; continue; }
            if (use_anchor) {
                bool bad = false;
                for (auto& e : gs[r0]) {
                    bool f = false;
                    for (auto& e1 : gs[r1]) if (e1.first == e.first) { f = true; break; }
                    if (!f) { V3 d = sub(P[r1], P[e.second]); if (dot(d, d) > alim2) { bad = true; break; } }
                }
                if (bad) { edge_goal++; continue; }
            }
            unsigned s0 = ~0u, s1 = ~0u;
            if (kind[i0] == K_Seam) {
                s0 = wedge[i0];
                s1 = (loop[i0] == i1) ? loopback[s0] : loop[s0];
                if (s0 == i0 || s1 == ~0u || remap[s1] != r1 || wedge[s0] != i0) continue;
            } else if (wedge[i0] != i0) continue;
            qadd(qv[r1], qv[r0]);
            if (use_anchor)
                for (auto& e : gs[r0]) {
                    bool f = false;
                    for (auto& e1 : gs[r1]) if (e1.first == e.first) { f = true; break; }
                    if (!f) gs[r1].push_back(e);
                }
            cremap[i0] = i1;
            if (s0 != ~0u) cremap[s0] = s1;
            locked[r0] = 1; locked[r1] = 1;
            tri_done += (kind[i0] == K_Border) ? 1 : 2; edges++;
            if (c.err > worst) worst = c.err;
        }
        if (!edges) break;
        passes++;
        for (size_t i = 0; i < nv; ++i) {
            if (loop[i] != ~0u) { unsigned l = loop[i], r = cremap[l]; loop[i] = (i == r) ? loop[l] : r; }
            if (loopback[i] != ~0u) { unsigned l = loopback[i], r = cremap[l]; loopback[i] = (i == r) ? loopback[l] : r; }
        }
        size_t w = 0;
        for (size_t t = 0; t < count; t += 3) {
            unsigned a = cremap[I[t]], b = cremap[I[t + 1]], c = cremap[I[t + 2]];
            if (a != b && b != c && a != c) { I[w] = a; I[w + 1] = b; I[w + 2] = c; TS[w / 3] = TS[t / 3]; w += 3; }
        }
        count = w;
    }
    std::memcpy(out, I.data(), count * sizeof(unsigned));
    if (out_src) std::memcpy(out_src, TS.data(), (count / 3) * sizeof(unsigned));
    if (out_err) *out_err = (float)std::sqrt(worst);
    if (stats) stats[4] = passes;
    return count;
}

}
