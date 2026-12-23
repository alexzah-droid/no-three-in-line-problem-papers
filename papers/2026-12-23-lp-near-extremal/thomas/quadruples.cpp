// Count sets whose every quadruple is feasible. Start with the least
// frequent cells to reduce the number of candidate extensions.
#include <algorithm>
#include <array>
#include <cassert>
#include <cstdint>
#include <iostream>
#include <numeric>
#include <sstream>
#include <string>
#include <vector>
using namespace std;
using Quad=array<int,4>;
constexpr int G=5625, cap=14;
constexpr unsigned bits=24;
uint64_t table[1u<<bits], counts[cap+1];
int order_by_rank[G], rank_of[G], freq[G];
vector<int> prefix, witness;

uint64_t key(int a,int b,int c,int d) {
    return (uint64_t(a)<<39) | (uint64_t(b)<<26) | (uint64_t(c)<<13) | d;
}
uint64_t& slot(uint64_t x) {
    auto i=(x*11400714819323198485ull)>>(64-bits);
    while (table[i] && table[i]!=x) i=(i+1)%size(table);
    return table[i];
}

// Every single extension already passes all tests with this prefix.
// After choosing p, only quadruples with p, q and two prefix cells remain.
void extend_family(const vector<int>& options) {
    const int k=prefix.size();
    counts[k+1]+=options.size();
    if (!options.empty() && k+1>int(witness.size())) {
        witness=prefix;
        witness.push_back(options.front());
    }
    if (k+1==cap) return;
    vector<int> next;
    for (size_t s=0;s+1<options.size();++s) {
        next.clear();
        int p=options[s];
        for (size_t t=s+1;t<options.size();++t) {
            int q=options[t];
            bool ok=true;
            for (int i=0;i<k && ok;++i) for (int j=i+1;j<k;++j)
                if (!slot(key(prefix[i],prefix[j],p,q))) { ok=false; break; }
            if (ok) next.push_back(q);
        }
        if (!next.empty()) {
            prefix.push_back(p);
            extend_family(next);
            prefix.pop_back();
        }
    }
}

int main(int argc, char** argv) {
    // Default input contains rotation representatives for T148.
    // C148 is asymmetric. Its input already lists each feasible four-set.
    if(argc>2 || (argc==2 && string(argv[1])!="--asymmetric"))return 2;
    int rotations = argc==1 ? 4 : 1;
    string row;
    vector<Quad> quads;
    while (getline(cin,row) && row!="done") {
        if (row.substr(0,4)!="set ") continue;
        istringstream stream(row.substr(4));
        Quad q; int more;
        for (int& v:q) if (!(stream>>v) || v<0 || v>=G) return 2;
        if (stream>>more) continue;
        for (int r=0;r<rotations;++r) {
            sort(q.begin(),q.end());
            assert(adjacent_find(q.begin(),q.end())==q.end());
            quads.push_back(q);
            for (int& v:q) v=(74-v%75)*75+v/75;
        }
    }
    if (row!="done" || quads.empty() || quads.size()>=size(table)/2) return 2;
    sort(quads.begin(),quads.end());
    quads.erase(unique(quads.begin(),quads.end()),quads.end());
    for (auto& q:quads) for (int p:q) ++freq[p];
    iota(begin(order_by_rank),end(order_by_rank),0);
    stable_sort(begin(order_by_rank),end(order_by_rank),[](int a,int b){return freq[a]<freq[b];});
    for (int i=0;i<G;++i) rank_of[order_by_rank[i]]=i;
    for (auto& q:quads) {
        for (int& p:q) p=rank_of[p];
        sort(q.begin(),q.end());
        auto x=key(q[0],q[1],q[2],q[3]);
        slot(x)=x;
    }
    sort(quads.begin(),quads.end());
    vector<int> options;
    for (size_t i=0;i<quads.size();) {
        prefix.assign(quads[i].begin(),quads[i].begin()+3);
        options.clear();
        do {
            options.push_back(quads[i++][3]);
        } while (i<quads.size() && equal(prefix.begin(),prefix.end(),quads[i].begin()));
        extend_family(options);
    }
    assert(counts[4]==quads.size());
    assert(!counts[cap]);
    for (int k=4;k<=(rotations==4?13:cap);++k) cout<<k<<" "<<counts[k]<<"\n";
    cout<<"example";
    for (int p:witness) cout<<" "<<order_by_rank[p];
    cout<<endl;
}
