// Exact independent-set decision on a simple graph of at most 320 vertices.
// Input, repeatable: n m target, then m pairs of zero-based vertex indices.
#include <cstdint>
#include <iostream>
#include <stdexcept>

namespace {
constexpr int W = 5, limit = 64*W;
using Word = std::uint64_t;
struct Set {
    Word w[W]{};
    void add(int v) { w[v/64] |= Word(1) << (v%64); }
    void drop(int v) { w[v/64] &= ~(Word(1) << (v%64)); }
    bool has(int v) const { return (w[v/64] >> (v%64)) & 1; }
    int first() const {
        for (int i=0; i<W; ++i) if (w[i]) return 64*i + __builtin_ctzll(w[i]);
        return -1;
    }
    int size() const {
        int n=0;
        for (auto x:w) n+=__builtin_popcountll(x);
        return n;
    }
    Set operator&(const Set &b) const {
        Set r;
        for (int i=0; i<W; ++i) r.w[i]=w[i]&b.w[i];
        return r;
    }
    Set operator|(const Set &b) const {
        Set r;
        for (int i=0; i<W; ++i) r.w[i]=w[i]|b.w[i];
        return r;
    }
    Set operator-(const Set &b) const {
        Set r;
        for (int i=0; i<W; ++i) r.w[i]=w[i]&~b.w[i];
        return r;
    }
};
std::uint64_t calls;
struct Graph {
    Set adj[limit];

    // Partition live vertices into cliques. Stop as soon as the bound is useless.
    bool too_few(Set live, int need) const {
        while (live.first()>=0) {
            if (--need==0) return false;
            Set pool=live;
            for (int v=pool.first(); v>=0; v=pool.first()) {
                live.drop(v);
                pool=pool&adj[v];
            }
        }
        return true;
    }

    bool possible(Set live, int need) {
        ++calls;
        while (need>0) {
            if (live.size()<need) return false;
            int pivot=-1, degree=-1;
            Set todo=live;
            for (int v=todo.first(); v>=0; v=todo.first()) {
                todo.drop(v);
                Set nb=adj[v]&live;
                int d=nb.size();
                if (d>2) {
                    if (d>degree) { degree=d; pivot=v; }
                    continue;
                }
                int a=nb.first();
                if (a>=0) nb.drop(a);
                int b=nb.first();
                if (d<2 || adj[a].has(b)) {
                    // A simplicial vertex can be chosen in some maximum set.
                    live.drop(v);
                    live=live-adj[v];
                } else {
                    // Fold a-v-b into v. Choosing v now stands for {a,b},
                    // skipping it stands for {v}. Either saves one vertex.
                    live.drop(a);
                    live.drop(b);
                    adj[v]=(adj[a]|adj[b])&live;
                    adj[v].drop(v);
                    Set rest=adj[v];
                    for (int u=rest.first(); u>=0; u=rest.first()) {
                        rest.drop(u);
                        adj[u].add(v);
                    }
                }
                --need;
                pivot=-1;
                break;
            }
            if (pivot<0) continue;
            // Delete a dominated neighbour: replace it by v in a maximum set.
            bool reduced=false;
            todo=live;
            for (int v=todo.first(); v>=0 && !reduced; v=todo.first()) {
                todo.drop(v);
                Set left=adj[v]&live;
                Set choices=left;
                for (int u=choices.first(); u>=0; u=choices.first()) {
                    choices.drop(u);
                    Set diff=left-adj[u];
                    diff.drop(u);
                    if (diff.first()<0) {
                        live.drop(u);
                        reduced=true;
                        break;
                    }
                }
            }
            if (reduced) continue;
            if (too_few(live,need)) return false;
            live.drop(pivot);
            Graph include=*this; // folds in one branch must not affect its sibling
            return include.possible(live-adj[pivot],need-1) || possible(live,need);
        }
        return true;
    }
};
}

int main() {
    int n,m,k;
    for (;;) {
        // Check for clean EOF first. An overflowing final integer also sets eofbit.
        std::cin >> std::ws;
        if (std::cin.eof() && !std::cin.bad()) return 0;
        if (!(std::cin>>n>>m>>k) || n<0 || n>limit || m<0 || k<0) return 2;
        Graph g{};
        Set live;
        for (int i=0; i<n; ++i) live.add(i);
        for (int i=0; i<m; ++i) {
            int u,v;
            if (!(std::cin>>u>>v) || u<0 || u>=n || v<0 || v>=n || u==v || g.adj[u].has(v)) return 2;
            g.adj[u].add(v);
            g.adj[v].add(u);
        }
        calls=0;
        bool found=g.possible(live,k);
        std::cout << (found?"SAT":"UNSAT") << ' ' << calls << std::endl;
    }
}
