#include <algorithm>
#include <cstdint>
#include <cstdlib>
#include <iostream>

// Exact small-board search for |S| = 2n and seven new points.
// Usage: ./full_small n target [skip_orbits [limit_orbits]]
// Coordinates (x, y), both from 0 to n-1. Empty cells are indexed
// in increasing order. Old cells are indexed separately in the same order.
// For target 15 use the common-old-point lemma for double secants.
// A found witness ends the search. Only "complete" certifies exhaustion.
using namespace std;
using M=__uint128_t;
using U=uint32_t;
using Bit=__uint128_t;
inline int pc(U x){return __builtin_popcount(x);}
inline int bot(M x){
    return uint64_t(x) ? __builtin_ctzll(uint64_t(x)) : 64+__builtin_ctzll(uint64_t(x>>64));
}
inline int sizeOf(M x){return __builtin_popcountll(uint64_t(x))+__builtin_popcountll(uint64_t(x>>64));}
inline M bit(int x){return M(1)<<x;}
inline U mark(int x){return U(1)<<x;}
inline Bit cell(int x){return Bit(1)<<x;}
int n,N,H,goal,skip=0,limit=0;
uint64_t raw=0,canon=0,leaves=0;
int S[20],cols[10],holes[80],a[7];
Bit lines[100][100];
M ban[80][80], doubled[80], through[80][20];
U common[80][80];
U d0[80][1024],d1[80][1024],dou[80];
M c0[80][1024],c1[80][1024];
int covered[80];
inline U mapDir(int i,U f){return d0[i][f&1023]|d1[i][f>>10];}
inline M odd(int i,U f){return c0[i][f&1023]^c1[i][f>>10];}
U hit[80][80],nearby[80][20];
bool collinear(int i,int j,int k){
    return (i/n-k/n)*(j%n-k%n)==(j/n-k/n)*(i%n-k%n);
}
int transform(int p,int t){
    int x=p/n,y=p%n;
    if(t&1)x=n-1-x;
    if(t&2)y=n-1-y;
    if(t&4)swap(x,y);
    return x*n+y;
}
// Retain the lexicographically first old set in its dihedral orbit.
bool canonical(){
    int q[20];
    for(int t=1;t<8;t++){
        for(int i=0;i<N;i++)q[i]=transform(S[i],t);
        sort(q,q+N);
        if(lexicographical_compare(q,q+N,S,S+N))return false;
    }
    return true;
}
void printPoints(const int *v,int l) {
    cout<<'[';
    for(int j=0;j<l;j++)cout<<(j?",":"")<<'['<<v[j]/n<<','<<v[j]%n<<']';
    cout<<"]\n";
}
U adj[20];
bool independent(U allow, int need) {
    if(need<=1)return need<=0||allow;
    while(pc(allow)>=need){
        int i=bot(allow); allow^=mark(i);
        if(independent(allow&~adj[i],need-1))return true;
    }
    return false;
}
// Here mask excludes all old points lying on new-new secants.
// Retained old pairs must avoid the edges blocked by single new points.
bool recover(U mask,int need,int omit) {
    if(pc(mask)<need)return false;
    if(need==1)return true;
    for(U q=mask;q;q&=q-1) {
        int i=bot(q);
        U b=0;
        for(int k=0;k<7;k++)if(k!=omit)b|=nearby[a[k]][i];
        adj[i]=b;
    }
    return independent(mask,need);
}
int cost(int omit) {
    U f=0;
    for(int j=0;j<7;j++)if(j!=omit)
        for(int k=0;k<j;k++)if(k!=omit)f|=hit[a[j]][a[k]];
    for(int p=N;p>0;p--)if(recover((mark(N)-1)^f,p,omit))return N-p;
    return N;
}
// F: old points on secants of the prefix. exc: same without p.
// q: old pairs through p with both endpoints outside F.
// The second term counts distinct lines through p and F \ exc.
inline int gain(int p,U F,U exc){
    const int q=covered[p]-pc(mapDir(p,F)&dou[p]);
    return min(q,N-goal)+pc(mapDir(p,F&~exc));
}
template<int K> U missing(int i) {
    U m=0;
    for(int j=0;j<K;j++)if(i!=j)
        for(int l=0;l<j;l++)if(l!=i)m|=hit[a[j]][a[l]];
    return m;
}
// The bound on the possible gain from omitting p increases by at most
// one per future insertion. When we need every increment and q is not
// capped, every candidate must see exactly one current unforced old
// point on its line with p. Test that parity by XOR lookups.
template<int K> M restrictTail(M choices,U F) {
    const int want=goal-11-(7-K);
    for(int i=0;i<K;i++){
        int p=a[i];
        int u=gain(p,F,missing<K>(i));
        if(u<want)return 0;
        if(u==want&&covered[p]-pc(mapDir(p,F)&dou[p])<=N-goal){
            choices&=odd(p,(mark(N)-1)^F);
            if(!choices)return 0;
        }
    }
    return choices;
}
void check(U F,U prefix) {
    ++leaves;
    if(gain(a[6],F,prefix)<goal-11)return;
    for(int i=0;i<6;i++)if(gain(a[i],F,missing<7>(i))<goal-11)return;
    if(recover((mark(N)-1)^F,N-goal+1,7))return;
    for(int i=0;i<7;i++){
        U f=0;
        for(int j=0;j<7;j++)if(j!=i)
            for(int k=0;k<j;k++)if(k!=i)f|=hit[a[j]][a[k]];
        if(!recover((mark(N)-1)^f,N-11,i))return;
    }
    cout<<"found n="<<n<<" goal="<<goal<<" canon="<<canon<<" leaves="<<leaves<<'\n';
    printPoints(S,N); int A[7];for(int i=0;i<7;i++)A[i]=holes[a[i]];
    printPoints(A,7);
    for(int i=0;i<8;i++)cout<<(i?" ":"")<<cost(i);
    cout<<'\n';
    exit(0);
}
template<bool Tight>
void walk(int k,M cand,U f,U intersection){
    if(Tight&&k==4)cand=restrictTail<4>(cand,f);
    if(k==5)cand=restrictTail<5>(cand,f);
    if(k==6)cand=restrictTail<6>(cand,f);
    while(cand){
        int p=bot(cand);cand&=cand-1;
        a[k]=p;
        U nf=f,nr=intersection;M nxt=cand;
        for(int i=0;i<k;i++){
            int u=a[i];
            nf|=hit[p][u];
            nxt&=~ban[p][u];
            if(Tight)nr&=common[p][u];
        }
        if(Tight&&!nr)continue;
        if(k==6){check(nf,f);continue;}
        if(pc(nf)>11)continue;
        // Intersect old endpoint sets of every double secant. If only one
        // new point was added without shrinking the intersection, only
        // the possible double secants through that point need updating.
        if(Tight&&nr!=~U(0)){
            int a1=bot(nr),a2=bot((nr & (nr-1)) ? (nr & (nr-1)) : nr);
            for(int j=intersection==nr?k:0;j<=k;j++){
                int u=a[j];
                nxt&=~doubled[u]|through[u][a1]|through[u][a2];
            }
        }
        if(sizeOf(nxt)>=6-k)walk<Tight>(k+1,nxt,nf,nr);
    }
}
void board(){
    ++raw;
    if(!canonical())return;
    ++canon;
    if(canon<=M(skip))return;
    int L=0;
    for(int p=0;p<n*n;p++)if(!binary_search(S,S+N,p))holes[L++]=p;
    for(int i=0;i<H;i++){
        doubled[i]=0; fill(through[i],through[i]+N,0);
    }
    for(int i=0;i<H;i++){
        int p=holes[i];
        for(int j=0;j<i;j++){
            Bit line=lines[p][holes[j]];
            U old=0; M future=0;
            for(int l=0;l<N;l++)if(line&cell(S[l]))old|=mark(l);
            for(int l=i+1;l<H;l++)if(line&cell(holes[l]))future|=bit(l);
            hit[i][j]=hit[j][i]=old;ban[i][j]=future;
            common[i][j]=~U(0);
            if(pc(old)==2){
                common[i][j]=old;
                doubled[j]|=bit(i);
                for(U t=old;t;t&=t-1)through[j][bot(t)]|=bit(i);
            }
        }
        for(int j=0;j<N;j++){
            U b=0;
            for(int l=0;l<N;l++)if(j!=l&&collinear(p,S[j],S[l]))b|=mark(l);
            nearby[i][j]=b;
        }
    }
    if(goal==15){
        // Two distinct double secants cannot share a new point: they
        // would have to share an old point too, hence be the same line.
        for(int p=0;p<H;p++)for(int j=0;j<p;j++)
            ban[p][j]|=common[p][j]!=~U(0) ? (doubled[p]|doubled[j])
                                               : (doubled[p]&doubled[j]);
    }
    for(int p=0;p<H;p++){
        // Two halves of up to ten old points. OR maps a subset to one
        // canonical old representative per direction through p. XOR
        // finds all future cells seeing one old point of the subset.
        U rep[20];M future[20];
        dou[p]=0;
        for(int i=0;i<N;i++){
            rep[i]=mark(bot(mark(i)|nearby[p][i]));
            if(nearby[p][i])dou[p]|=rep[i];
            future[i]=0;
            for(int j=p+1;j<H;j++)if(hit[p][j]&mark(i))future[i]|=bit(j);
        }
        covered[p]=pc(dou[p]);
        for(int t=1;t<(1<<10);t++){
            int u=t&(t-1),k=bot(t);
            d0[p][t]=d0[p][u]|rep[k]; c0[p][t]=c0[p][u]^future[k];
            if(k+10<N){
                d1[p][t]=d1[p][u]|rep[k+10]; c1[p][t]=c1[p][u]^future[k+10];
            }
        }
    }
    if(goal==15)walk<true>(0,bit(H)-1,0,~U(0));
    else walk<false>(0,bit(H)-1,0,~U(0));
    if(canon%5==0||canon==1)cerr<<"finished canon="<<canon<<" leaves="<<leaves<<'\n';
    if(limit&&canon>=M(skip+limit)){cout<<"partial n="<<n<<" goal="<<goal<<" canon="<<canon<<" leaves="<<leaves<<'\n';exit(0);}
}
void old(int k,Bit forbid) {
    if(k==N){board();return;}
    int row=k/2;
    // Fill each row with two points. The column capacity forces
    // equality in all columns at a complete placement.
    for(int c=k%2?S[k-1]%n+1:0;c<n;c++) {
        int p=row*n+c;
        if(cols[c]>=2||(forbid&cell(p)))continue;
        S[k]=p;cols[c]++;
        Bit next=forbid;
        for(int j=0;j<k;j++)next|=lines[p][S[j]];
        old(k+1,next);
        cols[c]--;
    }
}
int main(int argc,char**argv){
    if(argc<3 || argc>5)return 2;
    n=atoi(argv[1]);goal=atoi(argv[2]);
    if(n<7||n>10||goal<13||goal>15||goal>2*n)return 2;
    N=2*n;H=n*n-N;
    if(argc>=4)skip=atoi(argv[3]);
    if(argc>=5)limit=atoi(argv[4]);
    if(skip<0||limit<0)return 2;
    for(int i=0;i<n*n;i++)for(int j=0;j<i;j++){
        Bit b=0;
        for(int p=0;p<n*n;p++)if(collinear(i,j,p))b|=cell(p);
        lines[i][j]=lines[j][i]=b;
    }
    old(0,0);
    cout<<(skip?"partial ":"complete ")<<"n="<<n<<" goal="<<goal<<" raw="<<raw<<" canon="<<canon<<" leaves="<<leaves<<'\n';
}
