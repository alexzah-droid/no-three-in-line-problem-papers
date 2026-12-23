// Independent replay on the four 75-square inputs. No solver includes,
// peeling, coloring, symmetry pruning or cap on the number of solutions.
// Arguments: coordinates, budget (11 or 12), test order (4 or 6).
// At order 4 emit the feasible quadruples for the separate join.
// At order 6 count both passing and jointly feasible sets up to size 14.
#ifdef NDEBUG
#error Compile with assertions enabled.
#endif
#include <algorithm>
#include <cassert>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <numeric>
#include <string>
#include <vector>
using namespace std;
constexpr int K=14, B=12, MAX=192;
struct Mask {
    uint64_t a[3]={};
    void set(int i){ a[i>>6]|=uint64_t(1)<<(i&63); }
    bool has(int i) const { return (a[i>>6]>>(i&63))&1; }
    int size() const { return __builtin_popcountll(a[0])+__builtin_popcountll(a[1])+__builtin_popcountll(a[2]); }
    Mask operator|(const Mask& m) const {return {{a[0]|m.a[0],a[1]|m.a[1],a[2]|m.a[2]}};}
    Mask operator&(const Mask& m) const {return {{a[0]&m.a[0],a[1]&m.a[1],a[2]&m.a[2]}};}
};
struct Edge {uint8_t a,b;};
struct Line {
    uint8_t a=255,b=255;
    void add(int v){ if(a==255)a=v; else {assert(a!=v && b==255); b=v;} }
    void apply(Mask& m) const {if(a!=255)m.set(a); if(b!=255)m.set(b);}
};
constexpr int n=75, N=148;
int r,t,cap;
struct Site { int x,y,b=0; Mask ends; Edge es[B]; };
vector<Site> s;
vector<int> old,support;
vector<vector<Line>> line;
bool straight(int a,int b,int c){
    auto &x=s[a],&y=s[b],&z=s[c];
    return (y.x-x.x)*(z.y-x.y)==(y.y-x.y)*(z.x-x.x);
}

// Minimum cover up to lim. A matching is a lower bound. On a leaf, some
// optimum takes its neighbor. Otherwise branch on taking a vertex or omitting
// it (then all its neighbors must be taken).
int cover(const Edge* e,int m,int lim){
    if(!m)return 0;
    if(lim<=0)return B+1;
    int d[MAX]={},best=-1,high=0,match=0;
    Mask used;
    for(int i=0;i<m;i++){
        auto [a,b]=e[i];
        if(!used.has(a)&&!used.has(b)){
            if(++match>lim)return B+1;
            used.set(a);used.set(b);
        }
        if(++d[a]>high){high=d[a];best=a;}
        if(++d[b]>high){high=d[b];best=b;}
    }
    if(high==1)return m;
    bool fixed=false;
    for(int i=0;i<m;i++){
        auto [a,b]=e[i];
        if(d[a]==1 || d[b]==1){best=d[a]==1?b:a;fixed=true;break;}
    }
    Edge rest[K*B]{}; int h=0;
    Mask adj;
    for(int i=0;i<m;i++){
        auto [a,b]=e[i];
        if(a==best) adj.set(b);
        else if(b==best) adj.set(a);
        else rest[h++]=e[i];
    }
    int cost=1+cover(rest,h,lim-1);
    int w=adj.size();
    if(fixed || cost==match || w>lim || w>=cost)return cost;
    int j=0;
    for(int i=0;i<h;i++) if(!adj.has(rest[i].a)&&!adj.has(rest[i].b))rest[j++]=rest[i];
    return min(cost,w+cover(rest,j,min(lim,cost-1)-w));
}

int solve(const int* a,int k,Mask f){
    int nf=f.size(),left=r-nf;
    if(left<0)return B+1;
    Edge es[K*B]; int m=0,matching=0;
    Mask used=f;
    for(int i=0;i<k;i++){
        const auto& p=s[a[i]];
        for(int j=0;j<p.b;j++){
            auto [u,v]=p.es[j];
            if(f.has(u)||f.has(v))continue;
            if(!used.has(u)&&!used.has(v)){
                if(++matching>left)return B+1;
                used.set(u);used.set(v);
            }
            es[m++]=p.es[j];
        }
    }
    // A duplicated blocker belongs to two new sites on its line. Both
    // endpoints would already be forced and hence excluded from es.
    if(m==matching)return nf+m;
    return nf+cover(es,m,left);
}
int a[K+1];
// Both last cells separately extend the prefix. Only t-subsets containing
// both can still fail. For k+1>t, choose their other t-2 points.
bool faces(int k){
    int z[K],idx[K];
    for(int j=0;j<t-2;j++)idx[j]=j;
    z[t-2]=a[k-1];z[t-1]=a[k];
    while(true){
        for(int j=0;j<t-2;j++)z[j]=a[idx[j]];
        Mask f;
        for(int i=1;i<t;i++)for(int j=0;j<i;j++)line[z[i]][z[j]].apply(f);
        if(solve(z,t,f)>r)return false;
        int j=t-3;
        while(j>=0 && idx[j]==(k-1)-(t-2)+j)--j;
        if(j<0)return true;
        ++idx[j];for(int h=j+1;h<t-2;h++)idx[h]=idx[h-1]+1;
    }
}
uint64_t pass[K+1],joint[K+1];
int best[K+1];
void count_set(int k,int cost){
    ++pass[k];
    if(cost<=r){
        ++joint[k];
        best[k]=min(best[k],cost);
    }
    if(t==4 && k==4) {
        cout<<"set";
        for(int j=0;j<k;j++)cout<<" "<<a[j];
        cout<<"\n";
    }
}
struct Option {int p,d;Mask forced;};
vector<Option> options[K+2];
void walk(int k,Mask ends){
    auto& curr=options[k];
    auto& tail=options[k+1];
    for(size_t i=0;i<curr.size();++i){
        auto [p,d,fp]=curr[i];a[k-1]=p;
        count_set(k,d);
        if(k==cap)continue;
        Mask relevant=ends|s[p].ends|fp;
        tail.clear();
        for(size_t j=i+1;j<curr.size();++j){
            const auto& nxt=curr[j]; int q=nxt.p;
            // Each q-blocker missing all old vertices relevant for the
            // enlarged prefix must cost a fresh deletion. Its blockers
            // are disjoint, and the overlap popcount bounds the exceptions.
            bool possible=d<=r && nxt.d<=r && (d+s[q].b<=r ||
                d+s[q].b-(relevant&s[q].ends).size()<=r);
            if(!possible && k<t)continue;
            Mask f=fp|nxt.forced;line[p][q].apply(f);
            if(k<t && f.size()>r)continue;
            bool bad=false;
            for(int h=0;h<k-1;h++)if(straight(a[h],p,q)){bad=true;break;}
            if(bad)continue;
            a[k]=q;
            int dc=possible?solve(a,k+1,f):B+1;
            if(dc<=r || (k>=t && faces(k)))tail.push_back({q,dc,f});
        }
        if(!tail.empty())walk(k+1,relevant);
    }
}

int main(int argc,char** argv){
    if(argc!=4)return 2;
    ios::sync_with_stdio(false);
    string budget=argv[2],order=argv[3];
    if((budget!="11" && budget!="12") || (order!="4" && order!="6"))return 2;
    r=stoi(budget); t=stoi(order);
    cap=t==4?4:K;
    fill(best,best+K+1,B+1);
    int L=n*n;
    vector<bool> used(L);
    s.resize(L);line.resize(L);
    ifstream in(argv[1]);assert(in);
    int x,y;
    while(in>>x){
        if(!(in>>y))return 2;
        assert(x>=0&&x<n&&y>=0&&y<n&&!used[x*n+y]);
        used[x*n+y]=true;old.push_back(x*n+y);
    }
    assert(in.eof()&&!in.bad());
    assert(old.size()==N);
    cout<<"board "<<n<<" "<<N<<" "<<r<<" "<<t<<"\n";
    for(int p=0;p<L;++p){s[p].x=p/n;s[p].y=p%n;}
    for(int p=0;p<L;++p){
        auto& z=s[p];
        for(int i=0;i<N;i++)for(int j=0;j<i;j++){
            if(p==old[i]||p==old[j]||!straight(p,old[i],old[j]))continue;
            assert(!used[p]);
            if(z.b<B)z.es[z.b]={uint8_t(i),uint8_t(j)};
            ++z.b;z.ends.set(i);z.ends.set(j);
        }
        if(!used[p] && z.b<=r){assert(z.ends.size()==2*z.b);support.push_back(p);}
    }
    stable_sort(support.begin(),support.end(),[](int p,int q){return s[p].b>s[q].b;});
    for(int p:support){
        line[p].resize(L);
        for(int i=0;i<N;++i){
            int dx=s[old[i]].x-s[p].x,dy=s[old[i]].y-s[p].y;
            int div=gcd(dx,dy);dx/=div;dy/=div;
            for(int sign:{1,-1})for(int u=s[p].x+sign*dx,v=s[p].y+sign*dy;
                 u>=0&&u<n&&v>=0&&v<n;u+=sign*dx,v+=sign*dy)
                line[p][n*u+v].add(i);
        }
        options[1].push_back({p,s[p].b,{}});
    }
    cout<<"support "<<support.size()<<endl;
    walk(1,{});
    for(int k=1;k<=cap;++k)
        cout<<"level "<<k<<" "<<pass[k]<<" "<<joint[k]<<" "<<(joint[k]?best[k]:-1)<<"\n";
    cout<<"done"<<endl;
    return cout.good()?0:1;
}
