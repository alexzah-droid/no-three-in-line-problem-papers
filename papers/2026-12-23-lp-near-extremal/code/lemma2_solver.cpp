#include <algorithm>
#include <array>
#include <chrono>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <numeric>
#include <sstream>
#include <string>
#include <vector>

using namespace std;

struct Bits148 {
    uint64_t w[3] = {0, 0, 0};
    inline void set(int i) { w[i >> 6] |= (1ULL << (i & 63)); }
    inline bool test(int i) const { return (w[i >> 6] >> (i & 63)) & 1ULL; }
    inline int popcount() const {
        return __builtin_popcountll(w[0]) + __builtin_popcountll(w[1]) + __builtin_popcountll(w[2]);
    }
    inline Bits148 operator|(const Bits148& o) const {
        return {{w[0] | o.w[0], w[1] | o.w[1], w[2] | o.w[2]}};
    }
    inline Bits148 operator&(const Bits148& o) const {
        return {{w[0] & o.w[0], w[1] & o.w[1], w[2] & o.w[2]}};
    }
    inline bool any() const { return (w[0] | w[1] | w[2]) != 0; }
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

// Exact minimum vertex cover size with upper bound limit.
// Returns true iff tau(G) <= limit, and if true sets out_tau and out_cover.
bool mvc_at_most(const vector<Edge>& edges, int limit, int& out_tau, Bits148& out_cover) {
    if (edges.empty()) {
        out_tau = 0;
        out_cover = {};
        return limit >= 0;
    }
    if (limit <= 0) return false;

    // Fast greedy maximal matching lower bound (each edge in matching needs >= 1 vertex)
    Bits148 matched = {};
    int match_sz = 0;
    for (const auto& e : edges) {
        if (!matched.test(e.u) && !matched.test(e.v)) {
            matched.set(e.u);
            matched.set(e.v);
            match_sz++;
            if (match_sz > limit) return false;
        }
    }

    // Count degrees and find max-degree vertex
    int deg[148] = {0};
    int max_v = -1, max_d = 0;
    for (const auto& e : edges) {
        deg[e.u]++;
        deg[e.v]++;
        if (deg[e.u] > max_d) { max_d = deg[e.u]; max_v = e.u; }
        if (deg[e.v] > max_d) { max_d = deg[e.v]; max_v = e.v; }
    }

    // If max degree == 1, graph is a matching of size edges.size()
    if (max_d == 1) {
        int m = (int)edges.size();
        if (m > limit) return false;
        out_tau = m;
        out_cover = {};
        for (const auto& e : edges) out_cover.set(e.u);
        return true;
    }

    // Branch 1: include max_v
    vector<Edge> e1;
    e1.reserve(edges.size());
    for (const auto& e : edges) {
        if (e.u != max_v && e.v != max_v) e1.push_back(e);
    }
    int best_tau = limit + 1;
    Bits148 best_cov = {};
    int t1 = 0;
    Bits148 c1 = {};
    if (mvc_at_most(e1, limit - 1, t1, c1)) {
        best_tau = 1 + t1;
        best_cov = c1;
        best_cov.set(max_v);
    }

    // Branch 2: exclude max_v -> must include all neighbors of max_v
    Bits148 nbrs = {};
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
        Bits148 c2 = {};
        if (mvc_at_most(e2, lim2, t2, c2)) {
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

// Compute exact d_S(A) <= r check. Returns true iff d_S(A) <= r.
bool check_d_at_most(
    const vector<int>& A_indices,
    const Bits148& F_mask,
    const vector<vector<Edge>>& ep_edges,
    int r,
    int& out_d,
    Bits148& out_R
) {
    int f_sz = F_mask.popcount();
    if (f_sz > r) return false;
    int rem = r - f_sz;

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
    Bits148 cov = {};
    if (!mvc_at_most(h_edges, rem, tau, cov)) return false;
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
    uint64_t solutions_found = 0;
};

int main(int argc, char** argv) {
    if (argc < 5) {
        cerr << "Usage: " << argv[0] << " <coords_file> <r> <target_k> <max_solutions> [cert_out]\n";
        return 1;
    }
    string coords_file = argv[1];
    int r = stoi(argv[2]);
    int target_k = stoi(argv[3]);
    int max_sols = stoi(argv[4]);
    string cert_out = (argc >= 6) ? argv[5] : "";

    auto t_start = chrono::steady_clock::now();

    const int N = 75;
    vector<Pt> S;
    {
        ifstream in(coords_file);
        int x, y;
        while (in >> x >> y) S.push_back({x, y});
    }
    int m = (int)S.size();
    bool in_S[75][75] = {};
    for (auto& p : S) in_S[p.x][p.y] = true;

    // Build E_p for all free cells
    vector<vector<Edge>> grid_E(N * N);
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

    // Extract P_r
    vector<Pt> Pr;
    vector<vector<Edge>> ep_edges;
    for (int x = 0; x < N; x++) {
        for (int y = 0; y < N; y++) {
            if (in_S[x][y]) continue;
            if ((int)grid_E[x * N + y].size() <= r) {
                Pr.push_back({x, y});
                ep_edges.push_back(grid_E[x * N + y]);
            }
        }
    }
    int M = (int)Pr.size();
    cout << "INFO r=" << r << " target_k=" << target_k << " |P_r|=" << M << endl;

    if (M < target_k) {
        cout << "RESULT UNSAT reason=P_r_too_small |P_r|=" << M << " < " << target_k << endl;
        if (!cert_out.empty()) {
            ofstream out(cert_out);
            out << "{\"r\":" << r << ",\"target_k\":" << target_k << ",\"result\":\"UNSAT\",\"Pr_size\":" << M << ",\"core_size\":0,\"nodes\":0}\n";
        }
        return 0;
    }

    // Pairwise compatibility graph G_r: edge (i,j) iff d_S({i,j}) <= r
    vector<vector<int>> adj(M);
    uint64_t total_pairs = 0, compat_pairs = 0;
    vector<vector<uint8_t>> is_compat(M, vector<uint8_t>(M, 0));

    for (int i = 0; i < M; i++) {
        for (int j = i + 1; j < M; j++) {
            total_pairs++;
            Bits148 Fij = {};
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
            Bits148 Rmask = {};
            vector<int> pair_vec = {i, j};
            if (check_d_at_most(pair_vec, Fij, ep_edges, r, dval, Rmask)) {
                is_compat[i][j] = is_compat[j][i] = 1;
                adj[i].push_back(j);
                adj[j].push_back(i);
                compat_pairs++;
            }
        }
    }

    auto t_graph = chrono::steady_clock::now();
    double graph_sec = chrono::duration<double>(t_graph - t_start).count();
    cout << "INFO compat_graph edges=" << compat_pairs << "/" << total_pairs
         << " density=" << (total_pairs ? (double)compat_pairs / total_pairs : 0.0)
         << " time=" << graph_sec << "s" << endl;

    // Iterated (target_k - 1)-core peeling
    vector<int> deg(M);
    vector<uint8_t> alive(M, 1);
    vector<int> q;
    for (int i = 0; i < M; i++) {
        deg[i] = (int)adj[i].size();
        if (deg[i] < target_k - 1) q.push_back(i);
    }
    int head = 0;
    while (head < (int)q.size()) {
        int u = q[head++];
        if (!alive[u]) continue;
        alive[u] = 0;
        for (int v : adj[u]) {
            if (alive[v]) {
                deg[v]--;
                if (deg[v] < target_k - 1) q.push_back(v);
            }
        }
    }

    vector<int> core_old_idx;
    for (int i = 0; i < M; i++) if (alive[i]) core_old_idx.push_back(i);
    int C = (int)core_old_idx.size();
    cout << "INFO (" << (target_k - 1) << ")-core size=" << C << " (peeled " << (M - C) << " vertices)" << endl;

    if (C < target_k) {
        auto t_end = chrono::steady_clock::now();
        double tot_sec = chrono::duration<double>(t_end - t_start).count();
        cout << "RESULT UNSAT reason=core_empty core_size=" << C << " time=" << tot_sec << "s" << endl;
        if (!cert_out.empty()) {
            ofstream out(cert_out);
            out << "{\"r\":" << r << ",\"target_k\":" << target_k << ",\"result\":\"UNSAT\","
                << "\"Pr_size\":" << M << ",\"compat_edges\":" << compat_pairs
                << ",\"total_pairs\":" << total_pairs
                << ",\"core_size\":" << C << ",\"nodes\":0,\"elapsed_sec\":" << tot_sec << "}\n";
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
    vector<vector<Bits148>> cFpair(C, vector<Bits148>(C));
    vector<vector<int>> c_fwd(C);
    int max_fwd_deg = 0;
    for (int i = 0; i < C; i++) {
        for (int j = i + 1; j < C; j++) {
            if (is_compat[degen_order[i]][degen_order[j]]) {
                ccompat[i][j] = ccompat[j][i] = 1;
                c_fwd[i].push_back(j);
                Bits148 Fij = {};
                for (int w = 0; w < m; w++) {
                    if (collinear(Cpts[i], Cpts[j], S[w])) Fij.set(w);
                }
                cFpair[i][j] = cFpair[j][i] = Fij;
            }
        }
        max_fwd_deg = max(max_fwd_deg, (int)c_fwd[i].size());
    }
    cout << "INFO degeneracy max_fwd_deg=" << max_fwd_deg << endl;

    SolverStats stats;
    vector<pair<vector<Pt>, vector<Pt>>> solutions;

    // Greedy coloring upper bound on clique size of cands
    auto color_bound = [&](const vector<int>& cands, int need) -> bool {
        int sz = (int)cands.size();
        if (sz < need) return false;
        if (need <= 1) return sz >= need;
        vector<int> color(sz, -1);
        int max_c = 0;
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
    };

    vector<int> cur_A;
    cur_A.reserve(target_k);

    auto dfs = [&](auto&& self, const vector<int>& cands, const Bits148& F_cur) -> void {
        if ((int)solutions.size() >= max_sols) return;
        int k = (int)cur_A.size();
        int need = target_k - k;
        if ((int)cands.size() < need) {
            stats.prune_cand_size++;
            return;
        }
        if (need >= 2 && !color_bound(cands, need)) {
            stats.prune_color++;
            return;
        }

        for (int idx = 0; idx < (int)cands.size(); idx++) {
            if ((int)cands.size() - idx < need) {
                stats.prune_cand_size++;
                break;
            }
            int v = cands[idx];
            stats.nodes++;

            bool col_bad = false;
            for (int a = 0; a < k && !col_bad; a++) {
                for (int b = a + 1; b < k; b++) {
                    if (collinear(Cpts[cur_A[a]], Cpts[cur_A[b]], Cpts[v])) {
                        col_bad = true;
                        break;
                    }
                }
            }
            if (col_bad) {
                stats.prune_collinear++;
                continue;
            }

            Bits148 F_new = F_cur;
            for (int a = 0; a < k; a++) {
                F_new = F_new | cFpair[cur_A[a]][v];
            }
            if (F_new.popcount() > r) {
                stats.prune_F++;
                continue;
            }

            cur_A.push_back(v);
            int dval = 0;
            Bits148 Rmask = {};
            if (!check_d_at_most(cur_A, F_new, Cep, r, dval, Rmask)) {
                stats.prune_mvc++;
                cur_A.pop_back();
                continue;
            }

            if ((int)cur_A.size() == target_k) {
                stats.solutions_found++;
                vector<Pt> A_pts, R_pts;
                for (int u : cur_A) A_pts.push_back(Cpts[u]);
                for (int i = 0; i < m; i++) if (Rmask.test(i)) R_pts.push_back(S[i]);
                solutions.push_back({A_pts, R_pts});
                cur_A.pop_back();
                if ((int)solutions.size() >= max_sols) return;
                continue;
            }

            vector<int> next_cands;
            next_cands.reserve(cands.size() - idx - 1);
            for (int j = idx + 1; j < (int)cands.size(); j++) {
                int u = cands[j];
                if (!ccompat[v][u]) continue;
                Bits148 Fu = F_new | cFpair[v][u];
                for (int a = 0; a < k; a++) Fu = Fu | cFpair[cur_A[a]][u];
                if (Fu.popcount() > r) continue;
                next_cands.push_back(u);
            }

            if ((int)next_cands.size() >= target_k - (int)cur_A.size()) {
                self(self, next_cands, F_new);
            } else {
                stats.prune_cand_size++;
            }

            cur_A.pop_back();
        }
    };

    for (int i = 0; i < C; i++) {
        if ((int)solutions.size() >= max_sols) break;
        if ((int)c_fwd[i].size() < target_k - 1) {
            stats.prune_cand_size++;
            continue;
        }
        cur_A.clear();
        cur_A.push_back(i);
        stats.nodes++;
        Bits148 F0 = {};
        dfs(dfs, c_fwd[i], F0);
    }

    auto t_end = chrono::steady_clock::now();
    double tot_sec = chrono::duration<double>(t_end - t_start).count();

    if (solutions.empty()) {
        cout << "RESULT UNSAT nodes=" << stats.nodes
             << " prune_col=" << stats.prune_collinear
             << " prune_F=" << stats.prune_F
             << " prune_mvc=" << stats.prune_mvc
             << " prune_cand=" << stats.prune_cand_size
             << " prune_color=" << stats.prune_color
             << " time=" << tot_sec << "s" << endl;
    } else {
        cout << "RESULT SAT count=" << solutions.size()
             << " nodes=" << stats.nodes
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
        out << "{\n"
            << "  \"r\": " << r << ",\n"
            << "  \"target_k\": " << target_k << ",\n"
            << "  \"result\": \"" << (solutions.empty() ? "UNSAT" : "SAT") << "\",\n"
            << "  \"Pr_size\": " << M << ",\n"
            << "  \"compat_edges\": " << compat_pairs << ",\n"
            << "  \"total_pairs\": " << total_pairs << ",\n"
            << "  \"core_size\": " << C << ",\n"
            << "  \"max_fwd_deg\": " << max_fwd_deg << ",\n"
            << "  \"nodes\": " << stats.nodes << ",\n"
            << "  \"prune_collinear\": " << stats.prune_collinear << ",\n"
            << "  \"prune_F\": " << stats.prune_F << ",\n"
            << "  \"prune_mvc\": " << stats.prune_mvc << ",\n"
            << "  \"prune_cand_size\": " << stats.prune_cand_size << ",\n"
            << "  \"prune_color\": " << stats.prune_color << ",\n"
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
    }
    return 0;
}
