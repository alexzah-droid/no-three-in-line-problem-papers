#include <algorithm>
#include <array>
#include <cctype>
#include <chrono>
#include <climits>
#include <cstdint>
#include <cstdlib>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <numeric>
#include <random>
#include <string>
#include <utility>
#include <vector>
#include "paired_shuffle.h"
using namespace std;

struct Pt { int x, y; };

string encode_rle(int n, vector<Pt> pts) {
    sort(pts.begin(), pts.end(), [](const Pt& a, const Pt& b) {
        return a.y != b.y ? a.y < b.y : a.x < b.x;
    });
    vector<string> tokens;
    auto push = [&](int cnt, char c) {
        if (cnt > 0) tokens.push_back((cnt > 1 ? to_string(cnt) : string("")) + c);
    };
    int x = 0, y = 0;
    for (auto [a, b] : pts) {
        if (b != y) { push(b - y, '$'); x = 0; y = b; }
        push(a - x, 'b');
        if (a == x && !tokens.empty() && tokens.back() == "o") tokens.back() = "2o";
        else push(1, 'o');
        x = a + 1;
    }
    tokens.push_back("!");
    string out = "x = " + to_string(n) + ", y = " + to_string(n) + "\n";
    string line;
    for (const auto& t : tokens) {
        if (line.size() + t.size() > 70) { out += line + "\n"; line.clear(); }
        line += t;
    }
    out += line + "\n";
    return out;
}

long long exact_triples(int N, const vector<Pt>& pts) {
    int m = (int)pts.size();
    vector<char> seen(N * N, 0);
    for (auto [x, y] : pts) {
        if (x < 0 || x >= N || y < 0 || y >= N) return -1;
        if (seen[y * N + x]) return -2;
        seen[y * N + x] = 1;
    }
    long long T = 0;
    for (int i = 0; i < m; i++) {
        long long x1 = pts[i].x, y1 = pts[i].y;
        for (int j = i + 1; j < m; j++) {
            long long dx1 = pts[j].x - x1, dy1 = pts[j].y - y1;
            for (int k = j + 1; k < m; k++) {
                long long dx2 = pts[k].x - x1, dy2 = pts[k].y - y1;
                if (dx1 * dy2 == dy1 * dx2) T++;
            }
        }
    }
    return T;
}

struct SymSolver {
    int N, sym, num_orbs; // sym = 4 (C4) or 2 (C2)
    vector<array<Pt, 4>> orb_pts;
    vector<int> cell_to_orb, active_orbs, orb_pos, col_cnt, gcd_tbl;
    vector<char> occ_cell;
    long long T;

    SymSolver(int N_, int sym_) : N(N_), sym(sym_),
        cell_to_orb(N_*N_, -1), col_cnt(N_*N_, 0), gcd_tbl((N_+1)*(N_+1), 0), occ_cell(N_*N_, 0), T(0) {
        for (int a = 0; a <= N; a++)
            for (int b = 0; b <= N; b++)
                gcd_tbl[a * (N + 1) + b] = std::gcd(a, b);
        int cx = N / 2, cy = N / 2;
        for (int y = 0; y < N; y++) {
            for (int x = 0; x < N; x++) {
                if (N % 2 == 1 && x == cx && y == cy) continue;
                if (cell_to_orb[y * N + x] != -1) continue;
                int id = (int)orb_pts.size();
                array<Pt, 4> arr{};
                if (sym == 4) {
                    int tx = x, ty = y;
                    for (int r = 0; r < 4; r++) {
                        arr[r] = {tx, ty};
                        cell_to_orb[ty * N + tx] = id;
                        int nx = N - 1 - ty, ny = tx;
                        tx = nx; ty = ny;
                    }
                } else {
                    arr[0] = {x, y};
                    arr[1] = {N - 1 - x, N - 1 - y};
                    cell_to_orb[y * N + x] = id;
                    cell_to_orb[(N - 1 - y) * N + (N - 1 - x)] = id;
                }
                orb_pts.push_back(arr);
            }
        }
        num_orbs = (int)orb_pts.size();
        orb_pos.assign(num_orbs, -1);
    }

    inline int fast_gcd(int a, int b) const { return gcd_tbl[a * (N + 1) + b]; }

    inline void update_line(int x1, int y1, int x2, int y2, int delta) {
        int dx = x2 - x1, dy = y2 - y1;
        int g = fast_gcd(dx < 0 ? -dx : dx, dy < 0 ? -dy : dy);
        int ux = dx / g, uy = dy / g;
        int cx = x1 + ux, cy = y1 + uy;
        while (cx >= 0 && cx < N && cy >= 0 && cy < N) {
            if (cx != x2 || cy != y2) col_cnt[cy * N + cx] += delta;
            cx += ux; cy += uy;
        }
        cx = x1 - ux; cy = y1 - uy;
        while (cx >= 0 && cx < N && cy >= 0 && cy < N) {
            col_cnt[cy * N + cx] += delta;
            cx -= ux; cy -= uy;
        }
    }

    inline int count_occ_on_line(int x1, int y1, int x2, int y2) const {
        int dx = x2 - x1, dy = y2 - y1;
        int g = fast_gcd(dx < 0 ? -dx : dx, dy < 0 ? -dy : dy);
        int ux = dx / g, uy = dy / g;
        int cnt = 0;
        int cx = x1 + ux, cy = y1 + uy;
        while (cx >= 0 && cx < N && cy >= 0 && cy < N) {
            if (cx != x2 || cy != y2) cnt += occ_cell[cy * N + cx];
            cx += ux; cy += uy;
        }
        cx = x1 - ux; cy = y1 - uy;
        while (cx >= 0 && cx < N && cy >= 0 && cy < N) {
            cnt += occ_cell[cy * N + cx];
            cx -= ux; cy -= uy;
        }
        return cnt;
    }

    inline int eval_add_orbit(int o) const {
        const auto& a = orb_pts[o];
        int c0 = col_cnt[a[0].y * N + a[0].x];
        if (sym == 4) {
            int cs = count_occ_on_line(a[0].x, a[0].y, a[1].x, a[1].y);
            int cd = count_occ_on_line(a[0].x, a[0].y, a[2].x, a[2].y);
            return 4 * c0 + 4 * cs + 2 * cd;
        } else {
            int cd = count_occ_on_line(a[0].x, a[0].y, a[1].x, a[1].y);
            return 2 * c0 + cd;
        }
    }

    void add_single_pt(int x, int y) {
        T += col_cnt[y * N + x];
        for (int o : active_orbs) {
            for (int r = 0; r < sym; r++) {
                Pt q = orb_pts[o][r];
                update_line(x, y, q.x, q.y, +1);
            }
        }
        occ_cell[y * N + x] = 1;
    }

    void add_orbit(int o) {
        const auto& a = orb_pts[o];
        // Add points one by one so intra-orbit pairs are also updated cleanly
        for (int r = 0; r < sym; r++) {
            int x = a[r].x, y = a[r].y;
            T += col_cnt[y * N + x];
            for (int ao : active_orbs) {
                for (int j = 0; j < sym; j++) {
                    Pt q = orb_pts[ao][j];
                    update_line(x, y, q.x, q.y, +1);
                }
            }
            for (int j = 0; j < r; j++) {
                update_line(x, y, a[j].x, a[j].y, +1);
            }
            occ_cell[y * N + x] = 1;
        }
        orb_pos[o] = (int)active_orbs.size();
        active_orbs.push_back(o);
    }

    void remove_orbit(int o) {
        int pos = orb_pos[o];
        int last = active_orbs.back();
        active_orbs[pos] = last;
        orb_pos[last] = pos;
        active_orbs.pop_back();
        orb_pos[o] = -1;

        const auto& a = orb_pts[o];
        for (int r = sym - 1; r >= 0; r--) {
            int x = a[r].x, y = a[r].y;
            occ_cell[y * N + x] = 0;
            for (int j = 0; j < r; j++) {
                update_line(x, y, a[j].x, a[j].y, -1);
            }
            for (int ao : active_orbs) {
                for (int j = 0; j < sym; j++) {
                    Pt q = orb_pts[ao][j];
                    update_line(x, y, q.x, q.y, -1);
                }
            }
            T -= col_cnt[y * N + x];
        }
    }

    vector<Pt> all_points() const {
        vector<Pt> res;
        res.reserve(active_orbs.size() * sym);
        for (int o : active_orbs)
            for (int r = 0; r < sym; r++) res.push_back(orb_pts[o][r]);
        return res;
    }

    int num_points() const { return (int)active_orbs.size() * sym; }

    void reset_to_orbs(const vector<int>& orbs) {
        fill(col_cnt.begin(), col_cnt.end(), 0);
        fill(occ_cell.begin(), occ_cell.end(), 0);
        fill(orb_pos.begin(), orb_pos.end(), -1);
        active_orbs.clear();
        T = 0;
        for (int o : orbs) add_orbit(o);
    }
};

int main(int argc, char** argv) {
    if (argc < 7) {
        cerr << "Usage: " << argv[0] << " N sym(4|2) save_min_k record_k time_limit_sec out_prefix [seed] [max_steps] [stop_k]\n";
        return 1;
    }
    int N = atoi(argv[1]);
    int sym = atoi(argv[2]);
    int save_min_k = atoi(argv[3]);
    int record_k = atoi(argv[4]);
    double time_limit = atof(argv[5]);
    string out_prefix = argv[6];
    uint64_t seed = (argc >= 8) ? stoull(argv[7]) : 42;

    SymSolver S(N, sym);
    const long long max_steps = argc >= 9 ? stoll(argv[8]) : LLONG_MAX;
    const int stop_k = argc >= 10 ? stoi(argv[9]) : INT_MAX;
    mt19937_64 rng(seed);
    auto t_start = chrono::steady_clock::now();

    auto add_best_orbit = [&]() {
        int best_d = INT_MAX;
        vector<int> best_os;
        for (int o = 0; o < S.num_orbs; o++) {
            if (S.orb_pos[o] != -1) continue;
            int d = S.eval_add_orbit(o);
            if (d < best_d) { best_d = d; best_os.clear(); best_os.push_back(o); }
            else if (d == best_d) best_os.push_back(o);
        }
        S.add_orbit(best_os[rng() % best_os.size()]);
    };

    // Greedy clean start
    while (true) {
        int best_d = INT_MAX;
        vector<int> best_os;
        for (int o = 0; o < S.num_orbs; o++) {
            if (S.orb_pos[o] != -1) continue;
            int d = S.eval_add_orbit(o);
            if (d < best_d) { best_d = d; best_os.clear(); best_os.push_back(o); }
            else if (d == best_d) best_os.push_back(o);
        }
        if (best_d > 0) break;
        S.add_orbit(best_os[rng() % best_os.size()]);
    }

    int best_clean_k = S.num_points();
    if (best_clean_k >= save_min_k) {
        auto pts = S.all_points();
        if (exact_triples(N, pts) == 0) {
            string fname = out_prefix + "_clean_n" + to_string(N) + "_k" + to_string(best_clean_k) + ".rle";
            ofstream fout(fname); fout << encode_rle(N, pts); fout.close();
        }
    }
    add_best_orbit();

    vector<int> tabu_orb(S.num_orbs, 0);
    long long step = 0;
    long long best_T_this_k = S.T;
    long long last_best_step = 0;
    vector<int> best_state_orbs = S.active_orbs;

    while (step < max_steps) {
        step++;
        if ((step & 255) == 0) {
            double elapsed = chrono::duration<double>(chrono::steady_clock::now() - t_start).count();
            if (time_limit > 0 && elapsed >= time_limit) break;
        }
        if (S.T == 0) {
            int k = S.num_points();
            if (k > best_clean_k) best_clean_k = k;
            if (k >= save_min_k) {
                auto pts = S.all_points();
                long long Tcheck = exact_triples(N, pts);
                if (Tcheck != 0) { cerr << "BUG: exact T=" << Tcheck << "\n"; return 2; }
                double elapsed = chrono::duration<double>(chrono::steady_clock::now() - t_start).count();
                string fname = out_prefix + "_clean_n" + to_string(N) + "_k" + to_string(k) + ".rle";
                ofstream fout(fname); fout << encode_rle(N, pts); fout.close();
                if (k > record_k) {
                    cout << "[RECORD!] N=" << N << " sym=C" << sym << " k=" << k << " T=0 step=" << step
                         << " elapsed=" << fixed << setprecision(2) << elapsed << "s saved " << fname << "\n" << flush;
                }
            }
            if (k >= stop_k) return 0;
            add_best_orbit();
            best_T_this_k = S.T;
            last_best_step = step;
            best_state_orbs = S.active_orbs;
            fill(tabu_orb.begin(), tabu_orb.end(), 0);
            continue;
        }

        if (S.T > best_T_this_k + 24 || (step - last_best_step > 3500)) {
            S.reset_to_orbs(best_state_orbs);
            for (int kick = 0; kick < 2; kick++) {
                int o_rem = S.active_orbs[rng() % S.active_orbs.size()];
                S.remove_orbit(o_rem);
                int best_o = -1, best_d = INT_MAX;
                for (int t = 0; t < 60; t++) {
                    int o = rng() % S.num_orbs;
                    if (S.orb_pos[o] != -1 || o == o_rem) continue;
                    int d = S.eval_add_orbit(o);
                    if (d < best_d) { best_d = d; best_o = o; }
                }
                if (best_o != -1) S.add_orbit(best_o); else S.add_orbit(o_rem);
            }
            fill(tabu_orb.begin(), tabu_orb.end(), 0);
            last_best_step = step;
        }

        vector<int> bad_orbs;
        for (int o : S.active_orbs) {
            Pt p = S.orb_pts[o][0];
            if (S.col_cnt[p.y * N + p.x] > 0) bad_orbs.push_back(o);
        }
        if (bad_orbs.empty()) {
            // Fallback: exact check if T>0 due to intra-orbit? Shouldn't happen since col_cnt includes all
            for (int o : S.active_orbs) bad_orbs.push_back(o);
        }
        if (bad_orbs.size() > 14) {
            paired_shuffle(bad_orbs, rng);
            bad_orbs.resize(14);
        }

        long long best_new_T = LLONG_MAX;
        int best_rem = -1, best_add = -1, ties = 0;
        for (int o_rem : bad_orbs) {
            S.remove_orbit(o_rem);
            long long base_T = S.T;
            for (int o_add = 0; o_add < S.num_orbs; o_add++) {
                if (S.orb_pos[o_add] != -1 || o_add == o_rem) continue;
                Pt p0 = S.orb_pts[o_add][0];
                if (base_T + (long long)sym * S.col_cnt[p0.y * N + p0.x] > best_new_T) continue;
                long long new_T = base_T + S.eval_add_orbit(o_add);
                if (new_T > best_new_T) continue;
                bool is_tabu = (tabu_orb[o_add] > step) && (new_T >= best_T_this_k) && (new_T > 0);
                if (is_tabu) continue;
                if (new_T < best_new_T) {
                    best_new_T = new_T; best_rem = o_rem; best_add = o_add; ties = 1;
                } else if (new_T == best_new_T) {
                    ties++;
                    if ((int)(rng() % ties) == 0) { best_rem = o_rem; best_add = o_add; }
                }
            }
            S.add_orbit(o_rem);
        }
        if (best_rem != -1) {
            S.remove_orbit(best_rem);
            S.add_orbit(best_add);
            tabu_orb[best_rem] = (int)step + 12 + (int)(rng() % 20);
            if (S.T < best_T_this_k) {
                best_T_this_k = S.T;
                best_state_orbs = S.active_orbs;
                last_best_step = step;
            }
        }
    }

    // Save near-miss if cur_k > record_k and best_T_this_k <= 12
    int cur_k = S.num_points();
    if (cur_k > record_k && best_T_this_k > 0 && best_T_this_k <= 12) {
        S.reset_to_orbs(best_state_orbs);
        auto pts = S.all_points();
        string fname = out_prefix + "_near_n" + to_string(N) + "_k" + to_string(cur_k) + "_T" + to_string(best_T_this_k) + ".rle";
        ofstream fout(fname); fout << encode_rle(N, pts); fout.close();
    }

    double elapsed = chrono::duration<double>(chrono::steady_clock::now() - t_start).count();
    cout << "SUMMARY N=" << N << " sym=C" << sym << " best_clean_k=" << best_clean_k
         << " cur_k=" << cur_k << " best_T=" << best_T_this_k
         << " steps=" << step << " elapsed=" << fixed << setprecision(2) << elapsed << "s\n";
    return 0;
}
