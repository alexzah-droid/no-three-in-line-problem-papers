// Enumerate all feasible prefixes until every branch has ended.
// Reuse the paper solver's types, collinearity test and exact cover routine.
#define main paper_main
#include "lemma2_solver_v2.cpp"
#undef main
#include <cassert>
#include <tuple>

constexpr int side=75, cells=side*side, old_n=148;
int id(Pt p) { return p.x*side+p.y; }
Pt point(int p) { return {p/side,p%side}; }
int rot(int p) { return (side-1-p%side)*side+p/side; }
int rep(int p) { return min({p,rot(p),rot(rot(p)),rot(rot(rot(p)))}); }
vector<Pt> old;
vector<vector<Edge>> blockers(cells);
vector<int> support, chosen;
int budget, output_from;
int best[cells+1];
uint64_t nodes[cells+1];

// A line through two new cells contains at most two old points.
struct Line {
    uint8_t u=255,v=255;
    void add(int i) {
        if (u==255) u=i;
        else { assert(v==255 && u!=i); v=i; }
    }
    void force(Bits192& f) const {
        if (u!=255) f.set(u);
        if (v!=255) f.set(v);
    }
};
vector<vector<Line>> lines(cells);
struct Option { int p; Bits192 forced; };

// Every option already extends the current prefix feasibly.
// Its forced mask includes all deletions required by new pairs.
void visit_tail(const vector<Option>& choices) {
    vector<Option> tail;
    for (size_t i=0;i<choices.size();++i) {
        auto [p,fp]=choices[i];
        chosen.push_back(p);
        int k=chosen.size();
        ++nodes[k];
        int d; Bits192 cover;
        if (check_d_at_most(chosen,fp,blockers,min(best[k]-1,budget),old_n,d,cover)) {
            best[k]=d;
            cout<<"best "<<k<<" "<<d;
            for (int a:chosen) cout<<" "<<a;
            for (int j=0;j<old_n;++j) if (cover.test(j)) cout<<" "<<id(old[j]);
            cout<<endl;
        }
        if (k>=output_from) {
            cout<<"set";
            for (int a:chosen) cout<<" "<<a;
            cout<<"\n";
        }
        tail.clear();
        for (size_t j=i+1;j<choices.size();++j) {
            auto [q,fq]=choices[j];
            bool bad=false;
            for (int h=0;h<k-1;++h)
                if (collinear(point(chosen[h]),point(p),point(q))) { bad=true; break; }
            if (bad) continue;
            Bits192 f=fp|fq;
            lines[p][q].force(f);
            if (f.popcount()>budget) continue;
            chosen.push_back(q);
            if (check_d_at_most(chosen,f,blockers,budget,old_n,d,cover))
                tail.push_back({q,f});
            chosen.pop_back();
        }
        if (!tail.empty()) visit_tail(tail);
        chosen.pop_back();
    }
}

int main(int argc,char** argv) {
    if (argc!=4) return 2;
    budget=stoi(argv[2]); output_from=stoi(argv[3]);
    assert(budget>=0 && budget<=14 && output_from>=1);
    fill(begin(best),end(best),old_n+1);
    ifstream in(argv[1]);
    bool used[cells]={};
    int x,y;
    while (in>>x>>y) {
        assert(x>=0 && y>=0 && x<side && y<side && !used[x*side+y]);
        used[x*side+y]=true;
        old.push_back({x,y});
    }
    assert(old.size()==old_n);
    for (int p=0;p<cells;++p) {
        assert(used[p]==used[rot(p)]);
        for (int i=0;i<old_n;++i) for (int j=i+1;j<old_n;++j) {
            if (p==id(old[i]) || p==id(old[j])) continue;
            if (collinear(point(p),old[i],old[j])) {
                assert(!used[p]);
                blockers[p].push_back({uint8_t(i),uint8_t(j)});
            }
        }
        if (!used[p] && int(blockers[p].size())<=budget) support.push_back(p);
    }
    // Order whole orbits by rotation-invariant keys, then break ties by cell ID.
    auto key=[](int p){return make_tuple(-int(blockers[p].size()),rep(p),p);};
    sort(support.begin(),support.end(),[&](int p,int q){return key(p)<key(q);});
    for (int p:support) {
        assert(rep(p)!=side*37+37 && blockers[p].size()==blockers[rot(p)].size());
        lines[p].resize(cells);
        auto [a,b]=point(p);
        for (int i=0;i<old_n;++i) {
            int dx=old[i].x-a,dy=old[i].y-b,g=gcd_int(dx,dy);
            dx/=g; dy/=g;
            for (int s:{1,-1})
                for (int u=a+s*dx,v=b+s*dy;u>=0&&u<side&&v>=0&&v<side;u+=s*dx,v+=s*dy)
                    lines[p][u*side+v].add(i);
        }
    }
    cout<<"support "<<support.size()<<endl;
    // Rotate a nonempty set so its first occupied orbit contributes its
    // least cell. The remaining insertions need not respect any symmetry.
    for (size_t i=0;i<support.size();++i) {
        int p=support[i];
        if (p!=rep(p)) continue;
        chosen={p};
        ++nodes[1];
        int d; Bits192 cover;
        if (check_d_at_most(chosen,{},blockers,min(best[1]-1,budget),old_n,d,cover)) {
            best[1]=d;
            cout<<"best 1 "<<d<<" "<<p;
            for (int j=0;j<old_n;++j) if (cover.test(j)) cout<<" "<<id(old[j]);
            cout<<endl;
        }
        vector<Option> choices;
        for (size_t j=i+1;j<support.size();++j) {
            int q=support[j];
            Bits192 f={}; lines[p][q].force(f);
            chosen.push_back(q);
            if (check_d_at_most(chosen,f,blockers,budget,old_n,d,cover))
                choices.push_back({q,f});
            chosen.pop_back();
        }
        visit_tail(choices);
        if (i%400==0) cerr<<"roots "<<i/4+1<<"/"<<support.size()/4<<endl;
    }
    for (int k=1;nodes[k];++k) cout<<"level "<<k<<" "<<best[k]<<" "<<nodes[k]<<"\n";
    cout<<"done"<<endl;
    return cout.good()?0:1;
}
