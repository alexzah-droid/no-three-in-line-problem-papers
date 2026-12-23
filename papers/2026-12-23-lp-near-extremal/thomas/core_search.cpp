// Greedy deletions on T148. The definitive replay uses the general Python rules.
#include <algorithm>
#include <array>
#include <iostream>
#include <numeric>
#include <random>
#include <stdexcept>
#include <vector>
using namespace std;

constexpr int n=75, N=148;
int x[N],y[N],old[n*n];
vector<int> line[N][N];
using Set = vector<int>;

// On T148 the only deficient rows and columns are 24 and 50 (zero-based).
// K union available cells equals S plus all unblocked outsider cells.
// A direction therefore saturates iff both deficient axes have no outsiders.
// Only axes with no outsiders can then force points. If no outsiders remain,
// this rule already adds all remaining points, covering total-count forcing.
bool recovers(const Set &seed) {
    array<bool,N> known{};
    array<bool,n*n> blocked{};
    int nx[n],ny[n],count=0,added[N];
    fill_n(nx,n,n);
    fill_n(ny,n,n);
    for (int i=0;i<N;++i) {
        --nx[x[i]];
        --ny[y[i]];
    }
    auto put = [&](int i){
        for (int j=0;j<count;++j) {
            for (int cell:line[i][added[j]]) if (!blocked[cell]){
                blocked[cell]=true;
                --nx[cell/n];
                --ny[cell%n];
            }
        }
        added[count++]=i;
        known[i]=true;
    };
    for (int i:seed) put(i);
    while (count<N) {
        bool vx=!nx[24] && !nx[50], vy=!ny[24] && !ny[50];
        if (!vx && !vy) return false;
        int before=count;
        for(int i=0;i<N;++i)
            if(!known[i] && ((vx && !nx[x[i]]) || (vy && !ny[y[i]]))) put(i);
        if (count==before) return false;
    }
    return true;
}

Set prune(Set seed) {
    Set kept;
    for (size_t j=0;j<seed.size();++j) {
        Set test=kept;
        test.insert(test.end(),seed.begin()+j+1,seed.end());
        if (!recovers(test)) kept.push_back(seed[j]);
    }
    return kept;
}

void emit(const char* type, int id, Set seed) {
    sort(seed.begin(),seed.end());
    cout << type << ' ' << id << ' ' << seed.size();
    for (int i:seed) cout << ' ' << i;
    cout << endl;
}

int main(int argc,char **argv) {
    const int steps=argc>1 ? stoi(argv[1]) : 1000;
    int nx[n]={},ny[n]={};
    for(int i=0;i<N;++i) {
        if(!(cin>>x[i]>>y[i]) || x[i]<0 || x[i]>=n || y[i]<0 || y[i]>=n ||
           (i && x[i]*n+y[i]<=x[i-1]*n+y[i-1]))
            throw runtime_error("expected sorted T148 points");
        old[x[i]*n+y[i]]=true;
        ++nx[x[i]]; ++ny[y[i]];
    }
    for(int i=0;i<n;++i)
        if(nx[i]!=ny[i] || nx[i]!=2-(i==24 || i==50)) throw runtime_error("wrong deficits");
    for(int i=0;i<N;++i) for(int j=0;j<i;++j) {
        int a=x[i]-x[j],b=y[i]-y[j],g=gcd(a,b);
        a/=g; b/=g;
        for(int s:{-1,1})
            for(int u=x[i]+s*a,v=y[i]+s*b; u>=0 && u<n && v>=0 && v<n; u+=s*a,v+=s*b)
                if(!old[n*u+v]) line[i][j].push_back(n*u+v);
        line[j][i]=line[i][j];
    }
    Set best, all(N);
    iota(all.begin(),all.end(),0);
    for(int i=0;i<N;++i) {
        Set p=prune(all);
        if (best.empty() || p.size()<best.size()) {
            best=p; emit("cyclic",i,best);
        }
        rotate(all.begin(),all.begin()+1,all.end());
    }
    mt19937 rng(23);
    Set cur=best;
    for(int i=1;i<=steps;++i) {
        // Add 1 to 5 unused points, then greedily prune in shuffled order.
        Set trial=cur;
        size_t target=cur.size()+1+rng()%5;
        while (trial.size()<target) {
            int v=rng()%N;
            if (find(trial.begin(),trial.end(),v)==trial.end()) trial.push_back(v);
        }
        for(size_t j=trial.size();j>1;--j) swap(trial[j-1],trial[rng()%j]);
        trial=prune(trial);
        if(trial.size()<=cur.size()) cur=trial;
        if(cur.size()<best.size()) {
            best=cur; emit("swap",i,best);
        }
    }
    emit("best",steps,best);
}
