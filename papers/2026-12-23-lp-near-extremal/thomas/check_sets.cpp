// Verify each emitted representative independently of the search and its cover routine.
// Input contains only true instances, so a simple branching verifier suffices.
#include <algorithm>
#include <array>
#include <cassert>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <map>
#include <numeric>
#include <sstream>
#include <string>
#include <vector>
using namespace std;

constexpr int n=75, G=n*n;
using Pair=pair<int,int>;
vector<Pair> edges[G];
vector<int> old;
bool original[G];

Pair slope(int p,int q) {
    int a=q/n-p/n, b=q%n-p%n;
    int g=gcd(a,b);
    assert(g);
    if (a<0 || (!a && b<0)) g=-g;
    return {a/g,b/g};
}

// Every pair of new sites forces all old sites in this direction.
vector<vector<int>> forced[G];
void prepare(int p) {
    if (!forced[p].empty()) return;
    forced[p].resize(G);
    map<Pair,vector<int>> groups;
    for (int i=0;i<148;++i) groups[slope(p,old[i])].push_back(i);
    for (const auto& entry:groups) {
        auto [a,b]=entry.first;
        const auto& group=entry.second;
        assert(group.size()<=2);
        if (group.size()==2) edges[p].emplace_back(group[0],group[1]);
        for (int sign:{1,-1})
            for (int x=p/n+sign*a,y=p%n+sign*b; x>=0 && x<n && y>=0 && y<n;
                 x+=sign*a,y+=sign*b)
                forced[p][x*n+y]=group;
    }
}

using Mask=array<bool,148>;
bool hit(const vector<Pair>& e,size_t j,Mask& del,int left) {
    while (j<e.size() && (del[e[j].first] || del[e[j].second])) ++j;
    if (j==e.size()) return left>=0;
    if (left<=0) return false;
    for (int v:{e[j].first,e[j].second}) {
        del[v]=true;
        if (hit(e,j+1,del,left-1)) return true;
        del[v]=false;
    }
    return false;
}

bool valid(const vector<int>& a,int r) {
    Mask del{};
    vector<Pair> e;
    for (size_t j=0;j<a.size();++j) {
        int p=a[j];
        if (p<0 || p>=G || original[p]) return false;
        prepare(p);
        e.insert(e.end(),edges[p].begin(),edges[p].end());
        for (size_t i=0;i<j;++i) {
            if (p==a[i]) return false;
            for (int v:forced[p][a[i]]) del[v]=true;
            for (size_t h=0;h<i;++h)
                if (slope(p,a[h])==slope(p,a[i])) return false;
        }
    }
    return hit(e,0,del,r-count(del.begin(),del.end(),true));
}

int main(int argc,char** argv) {
    if (argc!=3) return 2;
    ifstream in(argv[1]);
    int x,y;
    while (in>>x>>y) {
        if (x<0 || x>=n || y<0 || y>=n || original[x*n+y]) return 2;
        original[x*n+y]=true;
        old.push_back(x*n+y);
    }
    if (old.size()!=148) return 2;
    const int r=stoi(argv[2]);
    string row;
    map<int,int> totals,expected;
    int cutoff=r==11?4:8;
    while (getline(cin,row) && row!="done") {
        istringstream words(row);
        string tag;
        words>>tag;
        if (tag=="set") {
            vector<int> a;
            int p;
            while (words>>p) a.push_back(p);
            if (!valid(a,r)) return 1;
            ++totals[int(a.size())];
        }
        if (tag=="level") {
            int k,d,m;
            if (!(words>>k>>d>>m)) return 2;
            if (k>=cutoff) expected[k]=m;
        }
    }
    if (row!="done" || totals.empty() || totals!=expected) return 2;
    for (auto [k,t]:totals) cout<<r<<" "<<k<<" "<<t<<endl;
}
