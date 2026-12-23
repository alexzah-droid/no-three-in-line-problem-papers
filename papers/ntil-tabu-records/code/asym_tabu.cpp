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

pair<int, vector<Pt>> parse_rle(const string& path) {
    ifstream fin(path);
    string line, header, data;
    while (getline(fin, line)) {
        size_t a = line.find_first_not_of(" \t\r\n");
        if (a == string::npos) continue;
        size_t b = line.find_last_not_of(" \t\r\n");
        string s = line.substr(a, b - a + 1);
        if (s[0] == '#') continue;
        if (header.empty()) header = s;
        else data += s;
    }
    int n = stoi(header.substr(header.find('=') + 1));
    vector<Pt> pts;
    int x = 0, y = 0;
    for (size_t i = 0; i < data.size(); ) {
        if (data[i] == '!') break;
        if (isspace((unsigned char)data[i])) { i++; continue; }
        int run = 0;
        while (i < data.size() && isdigit((unsigned char)data[i])) {
            run = run * 10 + (data[i] - '0');
            i++;
        }
        if (run == 0) run = 1;
        char c = tolower((unsigned char)data[i++]);
        if (c == '$') { x = 0; y += run; }
        else if (c == 'b') { x += run; }
        else if (c == 'o') {
            for (int k = 0; k < run; k++) pts.push_back({x + k, y});
            x += run;
        }
    }
    return {n, pts};
}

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

struct Solver {
    int N;
    vector<Pt> pts;
    vector<int> occ, col_cnt, gcd_tbl;
    long long T;

    Solver(int N_) : N(N_), occ(N_*N_, -1), col_cnt(N_*N_, 0), gcd_tbl((N_+1)*(N_+1), 0), T(0) {
        for (int a = 0; a <= N; a++)
            for (int b = 0; b <= N; b++)
                gcd_tbl[a * (N + 1) + b] = std::gcd(a, b);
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

    void add_point(int x, int y) {
        int cell = y * N + x;
        int idx = (int)pts.size();
        T += col_cnt[cell];
        for (const auto& q : pts) update_line(x, y, q.x, q.y, +1);
        pts.push_back({x, y});
        occ[cell] = idx;
    }

    long long detach_point(int idx) {
        Pt p = pts[idx];
        int old_cell = p.y * N + p.x;
        occ[old_cell] = -1;
        int m = (int)pts.size();
        for (int i = 0; i < m; i++) {
            if (i == idx) continue;
            update_line(p.x, p.y, pts[i].x, pts[i].y, -1);
        }
        return T - col_cnt[old_cell];
    }

    void attach_point(int idx, int nx, int ny, long long base_T) {
        int new_cell = ny * N + nx;
        pts[idx] = {nx, ny};
        occ[new_cell] = idx;
        T = base_T + col_cnt[new_cell];
        int m = (int)pts.size();
        for (int i = 0; i < m; i++) {
            if (i == idx) continue;
            update_line(nx, ny, pts[i].x, pts[i].y, +1);
        }
    }

    void reset_to_pts(const vector<Pt>& saved) {
        pts.clear();
        fill(occ.begin(), occ.end(), -1);
        fill(col_cnt.begin(), col_cnt.end(), 0);
        T = 0;
        for (auto p : saved) add_point(p.x, p.y);
    }
};

int main(int argc, char** argv) {
    if (argc < 6) {
        cerr << "Usage: " << argv[0] << " in_rle|NONE N save_min_k time_limit_sec out_prefix [seed] [max_steps] [stop_k]\n";
        return 1;
    }
    string in_rle = argv[1];
    int N = atoi(argv[2]);
    int save_min_k = atoi(argv[3]);
    double time_limit = atof(argv[4]);
    string out_prefix = argv[5];
    uint64_t seed = (argc >= 7) ? stoull(argv[6]) : 42;

    const long long max_steps = argc >= 8 ? stoll(argv[7]) : LLONG_MAX;
    const int stop_k = argc >= 9 ? stoi(argv[8]) : INT_MAX;
    mt19937_64 rng(seed);
    auto t_start = chrono::steady_clock::now();
    Solver S(N);

    if (in_rle != "NONE") {
        if (!ifstream(in_rle)) { cerr << "Missing seed file\n"; return 1; }
        auto [n0, init_pts] = parse_rle(in_rle);
        if (N >= n0) {
            int shift = (N - n0) / 2;
            for (auto [x, y] : init_pts) S.add_point(x + shift, y + shift);
        } else {
            int best_cnt = -1, bx = 0, by = 0;
            for (int sy = 0; sy <= n0 - N; sy++) {
                for (int sx = 0; sx <= n0 - N; sx++) {
                    int cnt = 0;
                    for (auto [x, y] : init_pts) if (x >= sx && x < sx + N && y >= sy && y < sy + N) cnt++;
                    if (cnt > best_cnt) { best_cnt = cnt; bx = sx; by = sy; }
                }
            }
            for (auto [x, y] : init_pts)
                if (x >= bx && x < bx + N && y >= by && y < by + N)
                    S.add_point(x - bx, y - by);
        }
    } else {
        while (true) {
            int best_c = INT_MAX;
            vector<int> best_cells;
            for (int c = 0; c < N * N; c++) {
                if (S.occ[c] != -1) continue;
                int v = S.col_cnt[c];
                if (v < best_c) { best_c = v; best_cells.clear(); best_cells.push_back(c); }
                else if (v == best_c) best_cells.push_back(c);
            }
            if (best_c > 0) break;
            int chosen = best_cells[rng() % best_cells.size()];
            S.add_point(chosen % N, chosen / N);
        }
    }

    auto add_best_point = [&]() {
        int best_c = INT_MAX;
        vector<int> best_cells;
        for (int c = 0; c < N * N; c++) {
            if (S.occ[c] != -1) continue;
            int v = S.col_cnt[c];
            if (v < best_c) { best_c = v; best_cells.clear(); best_cells.push_back(c); }
            else if (v == best_c) best_cells.push_back(c);
        }
        int chosen = best_cells[rng() % best_cells.size()];
        S.add_point(chosen % N, chosen / N);
    };

    int best_clean_k = (S.T == 0) ? (int)S.pts.size() : 0;
    if (S.T == 0) {
        if (best_clean_k >= save_min_k && exact_triples(N, S.pts) == 0) {
            string fname = out_prefix + "_n" + to_string(N) + "_k" + to_string(best_clean_k) + ".rle";
            ofstream fout(fname); fout << encode_rle(N, S.pts); fout.close();
        }
        if (best_clean_k >= stop_k) return 0;
        add_best_point();
    }

    vector<int> tabu_cell(N * N, 0);
    long long step = 0;
    long long best_T_this_k = S.T;
    long long last_best_step = 0;
    vector<Pt> best_pts = S.pts;

    while (step < max_steps) {
        step++;
        if ((step & 255) == 0) {
            double elapsed = chrono::duration<double>(chrono::steady_clock::now() - t_start).count();
            if (time_limit > 0 && elapsed >= time_limit) break;
        }
        if (S.T == 0) {
            long long Tcheck = exact_triples(N, S.pts);
            if (Tcheck != 0) { cerr << "BUG: exact T=" << Tcheck << "\n"; return 2; }
            best_clean_k = (int)S.pts.size();
            if (best_clean_k >= save_min_k) {
                double elapsed = chrono::duration<double>(chrono::steady_clock::now() - t_start).count();
                string fname = out_prefix + "_n" + to_string(N) + "_k" + to_string(best_clean_k) + ".rle";
                ofstream fout(fname); fout << encode_rle(N, S.pts); fout.close();
                cout << "[CLEAN RECORD!] N=" << N << " k=" << best_clean_k << " T=0 step=" << step
                     << " elapsed=" << fixed << setprecision(2) << elapsed << "s saved " << fname << "\n" << flush;
            }
            if (best_clean_k >= stop_k) return 0;
            add_best_point();
            best_T_this_k = S.T;
            last_best_step = step;
            best_pts = S.pts;
            fill(tabu_cell.begin(), tabu_cell.end(), 0);
            continue;
        }

        if (S.T > best_T_this_k + 8 || (step - last_best_step > 2500)) {
            S.reset_to_pts(best_pts);
            for (int kick = 0; kick < 2; kick++) {
                int ri = rng() % S.pts.size();
                Pt op = S.pts[ri];
                long long bt = S.detach_point(ri);
                int bc = -1, bv = INT_MAX;
                for (int t = 0; t < 80; t++) {
                    int c = rng() % (N * N);
                    if (S.occ[c] != -1) continue;
                    if (S.col_cnt[c] < bv) { bv = S.col_cnt[c]; bc = c; }
                }
                if (bc != -1) S.attach_point(ri, bc % N, bc / N, bt);
                else S.attach_point(ri, op.x, op.y, bt);
            }
            fill(tabu_cell.begin(), tabu_cell.end(), 0);
            last_best_step = step;
        }

        int m = (int)S.pts.size();
        vector<int> bad_pts;
        for (int i = 0; i < m; i++) {
            if (S.col_cnt[S.pts[i].y * N + S.pts[i].x] > 0) bad_pts.push_back(i);
        }
        if (bad_pts.size() > 16) {
            paired_shuffle(bad_pts, rng);
            bad_pts.resize(16);
        }

        long long best_new_T = LLONG_MAX;
        int best_idx = -1, best_cell = -1, ties = 0;
        for (int idx : bad_pts) {
            Pt op = S.pts[idx];
            int old_cell = op.y * N + op.x;
            long long base_T = S.detach_point(idx);
            const int* cc = S.col_cnt.data();
            const int* oc = S.occ.data();
            int NN = N * N;
            for (int c = 0; c < NN; c++) {
                if (oc[c] != -1 || c == old_cell) continue;
                long long nt = base_T + cc[c];
                if (nt > best_new_T) continue;
                bool is_tabu = (tabu_cell[c] > step) && (nt >= best_T_this_k) && (nt > 0);
                if (is_tabu) continue;
                if (nt < best_new_T) {
                    best_new_T = nt; best_idx = idx; best_cell = c; ties = 1;
                } else if (nt == best_new_T) {
                    ties++;
                    if ((int)(rng() % ties) == 0) { best_idx = idx; best_cell = c; }
                }
            }
            S.attach_point(idx, op.x, op.y, base_T);
        }

        if (best_idx != -1) {
            Pt op = S.pts[best_idx];
            int old_cell = op.y * N + op.x;
            long long bt = S.detach_point(best_idx);
            S.attach_point(best_idx, best_cell % N, best_cell / N, bt);
            tabu_cell[old_cell] = (int)step + 15 + (int)(rng() % 25);
            if (S.T < best_T_this_k) {
                best_T_this_k = S.T;
                best_pts = S.pts;
                last_best_step = step;
            }
        }
    }

    double elapsed = chrono::duration<double>(chrono::steady_clock::now() - t_start).count();
    cout << "SUMMARY N=" << N << " best_clean_k=" << best_clean_k
         << " cur_k=" << S.pts.size() << " best_T=" << best_T_this_k
         << " steps=" << step << " elapsed=" << fixed << setprecision(2) << elapsed << "s\n";
    return 0;
}
