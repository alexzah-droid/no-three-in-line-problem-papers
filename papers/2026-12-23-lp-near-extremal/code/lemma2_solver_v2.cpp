#include <algorithm>
#include <array>
#include <atomic>
#include <chrono>
#include <charconv>
#include <cstddef>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <mutex>
#include <numeric>
#ifdef _OPENMP
#include <omp.h>
#else
static inline int omp_get_max_threads() { return 1; }
#endif
#include <sstream>
#include <string>
#include <vector>

using namespace std;

struct Bits192 {
    uint64_t w[3] = {0, 0, 0};
    inline void set(int i) { w[i >> 6] |= (1ULL << (i & 63)); }
    inline bool test(int i) const { return (w[i >> 6] >> (i & 63)) & 1ULL; }
    inline int popcount() const {
        return __builtin_popcountll(w[0]) + __builtin_popcountll(w[1]) + __builtin_popcountll(w[2]);
    }
    inline Bits192 operator|(const Bits192& o) const {
        return {{w[0] | o.w[0], w[1] | o.w[1], w[2] | o.w[2]}};
    }
    inline Bits192 operator&(const Bits192& o) const {
        return {{w[0] & o.w[0], w[1] & o.w[1], w[2] & o.w[2]}};
    }
};

struct Pt {
    int x, y;
};

static inline bool collinear(const Pt& a, const Pt& b, const Pt& c) {
    return (int64_t)(b.x - a.x) * (c.y - a.y) == (int64_t)(b.y - a.y) * (c.x - a.x);
}

static inline int gcd_int(int a, int b) {
    a = a < 0 ? -a : a;
    b = b < 0 ? -b : b;
    while (b) { int t = a % b; a = b; b = t; }
    return a;
}

struct Edge {
    uint8_t u, v;
};

bool mvc_at_most(const vector<Edge>& edges, int limit, int num_S, int& out_tau, Bits192& out_cover) {
    if (edges.empty()) {
        out_tau = 0;
        out_cover = {};
        return limit >= 0;
    }
    if (limit <= 0) return false;

    Bits192 matched = {};
    int match_sz = 0;
    for (const auto& e : edges) {
        if (!matched.test(e.u) && !matched.test(e.v)) {
            matched.set(e.u);
            matched.set(e.v);
            match_sz++;
            if (match_sz > limit) return false;
        }
    }

    vector<int> deg(num_S, 0);
    int max_v = -1, max_d = 0;
    for (const auto& e : edges) {
        deg[e.u]++;
        deg[e.v]++;
        if (deg[e.u] > max_d) { max_d = deg[e.u]; max_v = e.u; }
        if (deg[e.v] > max_d) { max_d = deg[e.v]; max_v = e.v; }
    }

    if (max_d == 1) {
        int m = (int)edges.size();
        if (m > limit) return false;
        out_tau = m;
        out_cover = {};
        for (const auto& e : edges) out_cover.set(e.u);
        return true;
    }

    vector<Edge> e1;
    e1.reserve(edges.size());
    for (const auto& e : edges) {
        if (e.u != max_v && e.v != max_v) e1.push_back(e);
    }
    int best_tau = limit + 1;
    Bits192 best_cov = {};
    int t1 = 0;
    Bits192 c1 = {};
    if (mvc_at_most(e1, limit - 1, num_S, t1, c1)) {
        best_tau = 1 + t1;
        best_cov = c1;
        best_cov.set(max_v);
    }

    Bits192 nbrs = {};
    for (const auto& e : edges) {
        if (e.u == max_v) nbrs.set(e.v);
        else if (e.v == max_v) nbrs.set(e.u);
    }
    int n_nbrs = nbrs.popcount();
    int lim2 = min(limit, best_tau - 1) - n_nbrs;
    if (lim2 >= 0) {
        vector<Edge> e2;
        e2.reserve(edges.size());
        for (const auto& e : edges) {
            if (!nbrs.test(e.u) && !nbrs.test(e.v)) e2.push_back(e);
        }
        int t2 = 0;
        Bits192 c2 = {};
        if (mvc_at_most(e2, lim2, num_S, t2, c2)) {
            best_tau = n_nbrs + t2;
            best_cov = c2 | nbrs;
        }
    }

    if (best_tau <= limit) {
        out_tau = best_tau;
        out_cover = best_cov;
        return true;
    }
    return false;
}

bool check_d_at_most(
    const vector<int>& A_indices,
    const Bits192& F_mask,
    const vector<vector<Edge>>& ep_edges,
    int r,
    int num_S,
    int& out_d,
    Bits192& out_R
) {
    int f_sz = F_mask.popcount();
    if (f_sz > r) return false;
    int rem = r - f_sz;

    // A matching in the residual graph lower-bounds the number of
    // further deletions. Stop early before allocating or sorting edges.
    Bits192 used = F_mask;
    int left = rem;
    for (int p : A_indices) {
        for (const auto& e : ep_edges[p]) {
            if (used.test(e.u) || used.test(e.v)) continue;
            if (--left < 0) return false;
            used.set(e.u);
            used.set(e.v);
        }
    }

    vector<Edge> h_edges;
    h_edges.reserve(A_indices.size() * r);
    for (int p : A_indices) {
        for (const auto& e : ep_edges[p]) {
            if (!F_mask.test(e.u) && !F_mask.test(e.v)) {
                h_edges.push_back(e);
            }
        }
    }
    if (h_edges.size() > 1) {
        sort(h_edges.begin(), h_edges.end(), [](const Edge& a, const Edge& b) {
            return (a.u < b.u) || (a.u == b.u && a.v < b.v);
        });
        h_edges.erase(unique(h_edges.begin(), h_edges.end(), [](const Edge& a, const Edge& b) {
            return a.u == b.u && a.v == b.v;
        }), h_edges.end());
    }

    int tau = 0;
    Bits192 cov = {};
    if (!mvc_at_most(h_edges, rem, num_S, tau, cov)) return false;
    out_d = f_sz + tau;
    out_R = F_mask | cov;
    return true;
}

struct SolverStats {
    uint64_t nodes = 0;
    uint64_t prune_collinear = 0;
    uint64_t prune_F = 0;
    uint64_t prune_mvc = 0;
    uint64_t prune_cand_size = 0;
    uint64_t prune_color = 0;
};

static bool integer_token(const string& token, int& value) {
    const char* end = token.data() + token.size();
    auto result = from_chars(token.data(), end, value);
    return result.ec == errc{} && result.ptr == end;
}

int main(int argc, char** argv) {
    if (argc < 5 || argc > 7) {
        cerr << "Usage: " << argv[0] << " <coords_file> <r> <target_k> <max_solutions> [cert_out] [grid_n]\n";
        return 1;
    }
    string coords_file = argv[1];
    int r, target_k, max_sols, N = 75;
    if (!integer_token(argv[2], r) || !integer_token(argv[3], target_k)
        || !integer_token(argv[4], max_sols) || (argc == 7 && !integer_token(argv[6], N))) {
        cerr << "ERROR: Expected whole decimal integer arguments\n";
        return 2;
    }
    string cert_out = (argc >= 6) ? argv[5] : "";

    if (r < 0 || target_k < 1 || max_sols < 1 || N < 2 || N > 10000) {
        cerr << "ERROR: Invalid arguments (require r >= 0, target_k >= 1, max_solutions >= 1, 2 <= grid_n <= 10000)\n";
        return 2;
    }

    auto t_start = chrono::steady_clock::now();

    vector<Pt> S;
    {
        ifstream in(coords_file);
        if (!in) {
            cerr << "ERROR: Cannot open coords file: " << coords_file << "\n";
            return 2;
        }
        string a, b;
        while (in >> a) {
            int x, y;
            if (!(in >> b) || !integer_token(a, x) || !integer_token(b, y)) {
                cerr << "ERROR: Malformed coordinate pair\n";
                return 2;
            }
            S.push_back({x, y});
            if (S.size() > 192) {
                cerr << "ERROR: Too many points\n";
                return 2;
            }
        }
        if (in.bad() || !in.eof()) {
            cerr << "ERROR: Failed reading coordinates\n";
            return 2;
        }
    }
    int m = (int)S.size();
    if (m < 2 || m > 192) {
        cerr << "ERROR: |S|=" << m << " outside supported range [2, 192]\n";
        return 2;
    }
    // No exchange can delete more than S. Bound the cover sentinel as well.
    r = min(r, m);
    int64_t grid_cells = (int64_t)N * (int64_t)N;
    vector<uint8_t> in_S((size_t)grid_cells, 0);
    for (const auto& p : S) {
        if (p.x < 0 || p.x >= N || p.y < 0 || p.y >= N) {
            cerr << "ERROR: Point (" << p.x << "," << p.y << ") out of bounds for grid_n=" << N << "\n";
            return 2;
        }
        int64_t idx = (int64_t)p.x * N + p.y;
        if (in_S[(size_t)idx]) {
            cerr << "ERROR: Duplicate coordinate (" << p.x << "," << p.y << ") in input set\n";
            return 2;
        }
        in_S[(size_t)idx] = 1;
    }
    for (int i = 0; i < m; i++) {
        for (int j = i + 1; j < m; j++) {
            for (int k = j + 1; k < m; k++) {
                if (collinear(S[i], S[j], S[k])) {
                    cerr << "ERROR: Input set S is not in general position (collinear triple)\n";
                    return 2;
                }
            }
        }
    }

    vector<vector<Edge>> grid_E((size_t)grid_cells);
    for (int i = 0; i < m; i++) {
        for (int j = i + 1; j < m; j++) {
            int dx = S[j].x - S[i].x;
            int dy = S[j].y - S[i].y;
            int g = gcd_int(dx, dy);
            int sx = dx / g, sy = dy / g;
            int x = S[i].x + sx, y = S[i].y + sy;
            while (x >= 0 && x < N && y >= 0 && y < N) {
                if (!(x == S[j].x && y == S[j].y)) {
                    grid_E[x * N + y].push_back({(uint8_t)i, (uint8_t)j});
                }
                x += sx; y += sy;
            }
            x = S[i].x - sx; y = S[i].y - sy;
            while (x >= 0 && x < N && y >= 0 && y < N) {
                grid_E[x * N + y].push_back({(uint8_t)i, (uint8_t)j});
                x -= sx; y -= sy;
            }
        }
    }

    vector<Pt> Pr;
    vector<vector<Edge>> ep_edges;
    for (int x = 0; x < N; x++) {
        for (int y = 0; y < N; y++) {
            if (in_S[x * N + y]) continue;
            if ((int)grid_E[x * N + y].size() <= r) {
                Pr.push_back({x, y});
                ep_edges.push_back(grid_E[x * N + y]);
            }
        }
    }
    int M = (int)Pr.size();
    cout << "INFO r=" << r << " target_k=" << target_k << " |P_r|=" << M << " threads=" << omp_get_max_threads() << endl;

    if (M < target_k) {
        auto t_end = chrono::steady_clock::now();
        double tot_sec = chrono::duration<double>(t_end - t_start).count();
        cout << "RESULT UNSAT reason=P_r_too_small |P_r|=" << M << " < " << target_k << endl;
        if (!cert_out.empty()) {
            ofstream out(cert_out);
            if (!out) {
                cerr << "ERROR: Cannot open certificate output file: " << cert_out << "\n";
                return 2;
            }
            out << "{\n"
                << "  \"grid_n\": " << N << ",\n"
                << "  \"r\": " << r << ",\n"
                << "  \"target_k\": " << target_k << ",\n"
                << "  \"result\": \"UNSAT\",\n"
                << "  \"reason\": \"P_r_too_small\",\n"
                << "  \"Pr_size\": " << M << ",\n"
                << "  \"elapsed_sec\": " << tot_sec << ",\n"
                << "  \"solutions\": []\n"
                << "}\n";
            out.close();
            if (!out.good()) {
                cerr << "ERROR: Failed writing certificate output file: " << cert_out << "\n";
                return 2;
            }
        }
        return 0;
    }

    vector<vector<uint8_t>> is_compat(M, vector<uint8_t>(M, 0));
    uint64_t total_pairs = (uint64_t)M * (M - 1) / 2;
    atomic<uint64_t> compat_pairs{0};

    #ifdef _OPENMP
    #pragma omp parallel for schedule(dynamic, 16)
    #endif
    for (int i = 0; i < M; i++) {
        vector<int> pair_vec = {i, 0};
        for (int j = i + 1; j < M; j++) {
            Bits192 Fij = {};
            int fcnt = 0;
            for (int w = 0; w < m; w++) {
                if (collinear(Pr[i], Pr[j], S[w])) {
                    Fij.set(w);
                    fcnt++;
                    if (fcnt > r) break;
                }
            }
            if (fcnt > r) continue;
            int dval = 0;
            Bits192 Rmask = {};
            pair_vec[1] = j;
            if (check_d_at_most(pair_vec, Fij, ep_edges, r, m, dval, Rmask)) {
                is_compat[i][j] = is_compat[j][i] = 1;
                compat_pairs.fetch_add(1, memory_order_relaxed);
            }
        }
    }

    vector<vector<int>> adj(M);
    for (int i = 0; i < M; i++) {
        for (int j = i + 1; j < M; j++) {
            if (is_compat[i][j]) {
                adj[i].push_back(j);
                adj[j].push_back(i);
            }
        }
    }

    auto t_graph = chrono::steady_clock::now();
    double graph_sec = chrono::duration<double>(t_graph - t_start).count();
    cout << "INFO compat_graph edges=" << compat_pairs.load() << "/" << total_pairs
         << " density=" << (total_pairs ? (double)compat_pairs.load() / total_pairs : 0.0)
         << " time=" << graph_sec << "s" << endl;

    // Iterated (target_k - 1)-core peeling
    vector<int> deg(M);
    vector<uint8_t> alive(M, 1);
    vector<int> q;
    for (int i = 0; i < M; i++) {
        deg[i] = (int)adj[i].size();
        if (deg[i] < target_k - 1) q.push_back(i);
    }
    std::size_t head = 0;
    while (head < q.size()) {
        int u = q[head++];
        if (!alive[u]) continue;
        alive[u] = 0;
        for (int v : adj[u]) {
            // Degrees only decrease. Enqueue v once, when it first falls below the threshold.
            if (alive[v] && --deg[v] == target_k - 2) q.push_back(v);
        }
    }

    vector<int> core_old_idx;
    for (int i = 0; i < M; i++) if (alive[i]) core_old_idx.push_back(i);
    int C = (int)core_old_idx.size();
    cout << "INFO (" << (target_k - 1) << ")-core size=" << C << " (peeled " << (M - C) << " vertices, "
         << q.size() << " queue entries)" << endl;

    if (C < target_k) {
        auto t_end = chrono::steady_clock::now();
        double tot_sec = chrono::duration<double>(t_end - t_start).count();
        cout << "RESULT UNSAT reason=core_empty core_size=" << C << " time=" << tot_sec << "s" << endl;
        if (!cert_out.empty()) {
            ofstream out(cert_out);
            if (!out) {
                cerr << "Cannot open " << cert_out << "\n";
                return 2;
            }
            out << "{\"reason\":\"core_empty\",\"solutions\":[],\"r\":" << r << ",\"target_k\":" << target_k << ",\"result\":\"UNSAT\","
                << "\"Pr_size\":" << M << ",\"compat_edges\":" << compat_pairs.load()
                << ",\"total_pairs\":" << total_pairs
                << ",\"core_size\":" << C << ",\"nodes\":0,\"elapsed_sec\":" << tot_sec << "}\n";
            out.close();
            if (!out) return 2;
        }
        return 0;
    }

    // Degeneracy ordering of core
    vector<int> old_to_core(M, -1);
    for (int i = 0; i < C; i++) old_to_core[core_old_idx[i]] = i;
    vector<vector<int>> cadj_tmp(C);
    for (int i = 0; i < C; i++) {
        int u = core_old_idx[i];
        for (int v : adj[u]) {
            if (old_to_core[v] != -1) cadj_tmp[i].push_back(old_to_core[v]);
        }
    }
    vector<int> cdeg(C);
    vector<uint8_t> cused(C, 0);
    for (int i = 0; i < C; i++) cdeg[i] = (int)cadj_tmp[i].size();
    vector<int> degen_order;
    degen_order.reserve(C);
    for (int step = 0; step < C; step++) {
        int best = -1, bd = 1e9;
        for (int i = 0; i < C; i++) {
            if (!cused[i] && cdeg[i] < bd) { bd = cdeg[i]; best = i; }
        }
        cused[best] = 1;
        degen_order.push_back(core_old_idx[best]);
        for (int nb : cadj_tmp[best]) if (!cused[nb]) cdeg[nb]--;
    }

    vector<Pt> Cpts(C);
    vector<vector<Edge>> Cep(C);
    for (int i = 0; i < C; i++) {
        Cpts[i] = Pr[degen_order[i]];
        Cep[i] = ep_edges[degen_order[i]];
    }
    vector<vector<uint8_t>> ccompat(C, vector<uint8_t>(C, 0));
    vector<vector<Bits192>> cFpair(C, vector<Bits192>(C));
    vector<vector<int>> c_fwd(C);
    int max_fwd_deg = 0;
    for (int i = 0; i < C; i++) {
        for (int j = i + 1; j < C; j++) {
            if (is_compat[degen_order[i]][degen_order[j]]) {
                ccompat[i][j] = ccompat[j][i] = 1;
                c_fwd[i].push_back(j);
                Bits192 Fij = {};
                for (int w = 0; w < m; w++) {
                    if (collinear(Cpts[i], Cpts[j], S[w])) Fij.set(w);
                }
                cFpair[i][j] = cFpair[j][i] = Fij;
            }
        }
        max_fwd_deg = max(max_fwd_deg, (int)c_fwd[i].size());
    }
    cout << "INFO degeneracy max_fwd_deg=" << max_fwd_deg << endl;

    atomic<bool> stop_flag{false};
    mutex sol_mtx;
    vector<pair<vector<Pt>, vector<Pt>>> solutions;

    atomic<uint64_t> tot_nodes{0}, tot_pcol{0}, tot_pF{0}, tot_pmvc{0}, tot_pcand{0}, tot_pcolor{0};

    #ifdef _OPENMP
    #pragma omp parallel
    #endif
    {
        SolverStats st;
        vector<int> cur_A;
        cur_A.reserve(target_k);

        auto color_bound = [&](const vector<int>& cands, int need) -> bool {
            int sz = (int)cands.size();
            if (sz < need) return false;
            if (need <= 1) return sz >= need;
            vector<int> color(sz, -1);
            int max_c = 0;
            if (need <= 64) {
                for (int i = 0; i < sz; i++) {
                    uint64_t used = 0;
                    int u = cands[i];
                    for (int j = 0; j < i; j++) {
                        if (ccompat[u][cands[j]] && color[j] < 64) {
                            used |= (1ULL << color[j]);
                        }
                    }
                    int c = 0;
                    while (c < 64 && ((used >> c) & 1ULL)) c++;
                    color[i] = c;
                    if (c + 1 > max_c) {
                        max_c = c + 1;
                        if (max_c >= need) return true;
                    }
                }
                return max_c >= need;
            }
            // General arbitrary-size greedy coloring (no 64-color cap)
            vector<int> used_stamp(sz + 1, 0);
            int stamp = 0;
            for (int i = 0; i < sz; i++) {
                stamp++;
                int u = cands[i];
                for (int j = 0; j < i; j++) {
                    if (ccompat[u][cands[j]]) {
                        used_stamp[color[j]] = stamp;
                    }
                }
                int c = 0;
                while (used_stamp[c] == stamp) c++;
                color[i] = c;
                if (c + 1 > max_c) {
                    max_c = c + 1;
                    if (max_c >= need) return true;
                }
            }
            return max_c >= need;
        };

        // Precondition: every u in cands ALREADY satisfies collinearity & d_S(cur_A U {u}) <= r!
        auto dfs = [&](auto&& self, const vector<int>& cands, const Bits192& F_cur) -> void {
            if (stop_flag.load(memory_order_relaxed)) return;
            int k = (int)cur_A.size();
            int need = target_k - k;
            if ((int)cands.size() < need) {
                st.prune_cand_size++;
                return;
            }
            if (need >= 2 && !color_bound(cands, need)) {
                st.prune_color++;
                return;
            }

            for (int idx = 0; idx < (int)cands.size(); idx++) {
                if (stop_flag.load(memory_order_relaxed)) return;
                if ((int)cands.size() - idx < need) {
                    st.prune_cand_size++;
                    break;
                }
                int v = cands[idx];
                st.nodes++;

                Bits192 F_new = F_cur;
                for (int a = 0; a < k; a++) {
                    F_new = F_new | cFpair[cur_A[a]][v];
                }

                cur_A.push_back(v);

                if ((int)cur_A.size() == target_k) {
                    int dval = 0;
                    Bits192 Rmask = {};
                    if (check_d_at_most(cur_A, F_new, Cep, r, m, dval, Rmask)) {
                        vector<Pt> A_pts, R_pts;
                        for (int u : cur_A) A_pts.push_back(Cpts[u]);
                        for (int i = 0; i < m; i++) if (Rmask.test(i)) R_pts.push_back(S[i]);
                        lock_guard<mutex> lk(sol_mtx);
                        if ((int)solutions.size() < max_sols) {
                            solutions.push_back({A_pts, R_pts});
                            if ((int)solutions.size() >= max_sols) stop_flag.store(true);
                        }
                    }
                    cur_A.pop_back();
                    continue;
                }

                // Monotone lookahead filter on remaining candidates > idx
                int rem_need = target_k - (int)cur_A.size();
                vector<int> next_cands;
                next_cands.reserve(cands.size() - idx - 1);
                int remaining_avail = (int)cands.size() - idx - 1;
                for (int j = idx + 1; j < (int)cands.size(); j++) {
                    if ((int)next_cands.size() + remaining_avail < rem_need) break;
                    remaining_avail--;
                    int u = cands[j];
                    if (!ccompat[v][u]) continue;
                    // Check collinearity of u with (cur_A[a], v) for a in 0..k-1
                    bool col_bad = false;
                    for (int a = 0; a < k; a++) {
                        if (collinear(Cpts[cur_A[a]], Cpts[v], Cpts[u])) {
                            col_bad = true;
                            break;
                        }
                    }
                    if (col_bad) {
                        st.prune_collinear++;
                        continue;
                    }
                    Bits192 Fu = F_new | cFpair[v][u];
                    for (int a = 0; a < k; a++) Fu = Fu | cFpair[cur_A[a]][u];
                    if (Fu.popcount() > r) {
                        st.prune_F++;
                        continue;
                    }
                    cur_A.push_back(u);
                    int dval = 0;
                    Bits192 Rmask = {};
                    bool ok = check_d_at_most(cur_A, Fu, Cep, r, m, dval, Rmask);
                    cur_A.pop_back();
                    if (!ok) {
                        st.prune_mvc++;
                        continue;
                    }
                    next_cands.push_back(u);
                }

                if ((int)next_cands.size() >= rem_need) {
                    self(self, next_cands, F_new);
                } else {
                    st.prune_cand_size++;
                }

                cur_A.pop_back();
            }
        };

        #ifdef _OPENMP
        #pragma omp for schedule(dynamic, 1)
        #endif
        for (int i = 0; i < C; i++) {
            if (stop_flag.load(memory_order_relaxed)) continue;
            if ((int)c_fwd[i].size() < target_k - 1) {
                st.prune_cand_size++;
                continue;
            }
            cur_A.clear();
            cur_A.push_back(i);
            st.nodes++;
            Bits192 F0 = {};
            if (target_k == 1) {
                int dval = 0;
                Bits192 Rmask = {};
                if (check_d_at_most(cur_A, F0, Cep, r, m, dval, Rmask)) {
                    vector<Pt> A_pts = {Cpts[i]}, R_pts;
                    for (int si = 0; si < m; si++) if (Rmask.test(si)) R_pts.push_back(S[si]);
                    lock_guard<mutex> lk(sol_mtx);
                    if ((int)solutions.size() < max_sols) {
                        solutions.push_back({A_pts, R_pts});
                        if ((int)solutions.size() >= max_sols) stop_flag.store(true);
                    }
                }
                continue;
            }
            dfs(dfs, c_fwd[i], F0);
        }

        tot_nodes.fetch_add(st.nodes);
        tot_pcol.fetch_add(st.prune_collinear);
        tot_pF.fetch_add(st.prune_F);
        tot_pmvc.fetch_add(st.prune_mvc);
        tot_pcand.fetch_add(st.prune_cand_size);
        tot_pcolor.fetch_add(st.prune_color);
    }

    auto t_end = chrono::steady_clock::now();
    double tot_sec = chrono::duration<double>(t_end - t_start).count();

    if (solutions.empty()) {
        cout << "RESULT UNSAT nodes=" << tot_nodes.load()
             << " prune_col=" << tot_pcol.load()
             << " prune_F=" << tot_pF.load()
             << " prune_mvc=" << tot_pmvc.load()
             << " prune_cand=" << tot_pcand.load()
             << " prune_color=" << tot_pcolor.load()
             << " time=" << tot_sec << "s" << endl;
    } else {
        cout << "RESULT SAT count=" << solutions.size()
             << " nodes=" << tot_nodes.load()
             << " time=" << tot_sec << "s" << endl;
        for (size_t si = 0; si < min<size_t>(solutions.size(), 5); si++) {
            cout << "  SOL " << si << " A=";
            for (auto& p : solutions[si].first) cout << "(" << p.x << "," << p.y << ") ";
            cout << " R=";
            for (auto& p : solutions[si].second) cout << "(" << p.x << "," << p.y << ") ";
            cout << endl;
        }
    }

    if (!cert_out.empty()) {
        ofstream out(cert_out);
        if (!out) {
            cerr << "ERROR: Cannot open certificate output file: " << cert_out << "\n";
            return 2;
        }
        out << "{\n"
            << "  \"r\": " << r << ",\n"
            << "  \"target_k\": " << target_k << ",\n"
            << "  \"result\": \"" << (solutions.empty() ? "UNSAT" : "SAT") << "\",\n"
            << "  \"Pr_size\": " << M << ",\n"
            << "  \"compat_edges\": " << compat_pairs.load() << ",\n"
            << "  \"total_pairs\": " << total_pairs << ",\n"
            << "  \"core_size\": " << C << ",\n"
            << "  \"max_fwd_deg\": " << max_fwd_deg << ",\n"
            << "  \"nodes\": " << tot_nodes.load() << ",\n"
            << "  \"prune_collinear\": " << tot_pcol.load() << ",\n"
            << "  \"prune_F\": " << tot_pF.load() << ",\n"
            << "  \"prune_mvc\": " << tot_pmvc.load() << ",\n"
            << "  \"prune_cand_size\": " << tot_pcand.load() << ",\n"
            << "  \"prune_color\": " << tot_pcolor.load() << ",\n"
            << "  \"elapsed_sec\": " << tot_sec << ",\n"
            << "  \"solutions\": [";
        for (size_t si = 0; si < solutions.size(); si++) {
            if (si) out << ",";
            out << "{\"A\":[";
            for (size_t a = 0; a < solutions[si].first.size(); a++) {
                if (a) out << ",";
                out << "[" << solutions[si].first[a].x << "," << solutions[si].first[a].y << "]";
            }
            out << "],\"R\":[";
            for (size_t b = 0; b < solutions[si].second.size(); b++) {
                if (b) out << ",";
                out << "[" << solutions[si].second[b].x << "," << solutions[si].second[b].y << "]";
            }
            out << "]}";
        }
        out << "]\n}\n";
        out.close();
        if (!out.good()) {
            cerr << "ERROR: Failed writing certificate output file: " << cert_out << "\n";
            return 2;
        }
    }
    return 0;
}
