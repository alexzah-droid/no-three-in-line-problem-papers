// Exhaustive 9x9 search with 16 old points for residual cliques of size 2..5.
// See Appendix C. Cell x*9+y represents (x,y). D4 canonicalization on A.
#include <cstdio>
#include <cstdlib>
#include <algorithm>
#include <cstdint>
using namespace std;
using M=__uint128_t;
using L=unsigned long long;
constexpr int n=9, N=n*n;
M bit(int i){return M(1)<<i;}
int pop(M m){return __builtin_popcountll(m)+__builtin_popcountll(m>>64);}
int low(M m){return L(m)?__builtin_ctzll(m):64+__builtin_ctzll(m>>64);}
bool fewer(M m,int k){for(;k>0;k--){if(!m)return true;m&=m-1;}return false;}
M cells=bit(N)-1, lines[N][N],axis[2*n],sym[8][N];
M S0,P,paired,releaseSet[7],comp[N],rays[N],unmet;
int A[7],need[7],R[6];
L trials,boards,cliq[6],prefix[6],tested[6],nodes[6];
int lo,hi;
bool col(int p,int q,int r){return (p/n-r/n)*(q%n-r%n)==(p%n-r%n)*(q/n-r/n);}
void init(){
 for(int i=0;i<N;i++){
  axis[i/n]|=bit(i);axis[n+i%n]|=bit(i);
  for(int j=0;j<N;j++)if(i!=j)
   for(int k=0;k<N;k++)if(i!=k&&j!=k&&col(i,j,k))lines[i][j]|=bit(k);
  for(int g=0;g<8;g++){
   int a=i/n,b=i%n;
   if(g&1)a=n-1-a;if(g&2)b=n-1-b;if(g&4)swap(a,b);
   sym[g][i]=bit(a*n+b);
  }
 }
}
void output(M v){
 printf("[");
 while(v){int p=low(v);v&=v-1;printf("[%d,%d]%s",p/n,p%n,v?",":"");}puts("]");
}
// Can we keep k old points after dropping new index i? Input is free of surviving secants.
bool independent(M v,int k,int i){
 if(k==0)return true;
 while(v){
  int w=low(v); v&=v-1;
  M u=v;
  for (int j=0;j<7;j++) if(j!=i)u&=~lines[w][A[j]];
  if(fewer(u,k-1))continue;
  if(independent(u,k-1,i))return true;
 }
 return false;
}
int rr;
// Complete the old set, spending at most waste slots on non-simple or repeated secants.
void search(M old,M q,int want,int waste){
 ++nodes[rr];
 if(want==0){
  ++tested[rr];
  for(int i=0;i<7;i++)
   if(!independent((old&releaseSet[i])|S0,5,i))return;
  puts("FOUND");output(P);output(old);fflush(stdout);exit(0);
 }
 if(pop(q)<want)return;
 for(int i=0;i<7;i++)if(fewer((q|old)&releaseSet[i],need[i]))return;
 int av[2]={},best=100,k=-1;
 for(int j=0;j<2*n;j++){
  int a=pop(axis[j]&q);if(!a)continue;
  int b=2-pop(axis[j]&old);
  av[j/n]+=min(a,b);
  if(a<best)best=a,k=j;
 }
 if(min(av[0],av[1])<want)return;
 int w=low(q&axis[k]);
 q^=bit(w);
 int spend=bool((paired&bit(w))||(rays[w]&old));
 if(waste>=spend){
  M u=q;
  for(M v=old;v;v&=v-1)u&=~lines[w][low(v)];
  if(waste==spend){
   u&=~(paired|rays[w]);
   if(spend)for(M v=old&~S0;v;v&=v-1)u&=~rays[low(v)];
  }
  search(old|bit(w),u,want-1,waste-spend);
 }
 search(old,q,want,waste);
}
// Test a fixed residual clique. used contains cells of new points colouring its edges.
void consider(int r,M rest,M q,M used){
 ++cliq[r];
 if((used&unmet)!=unmet)return;
 int required=28-pop(used),want=16-r;
 int waste=want-(required+1)/2;
 if(waste<0||pop(q)<want)return;
 for(int j=0;j<7;j++){
  int k=4-int(bool(bit(A[j])&used));
  need[j]=k;
  M v=q&releaseSet[j];if(fewer(v,k))return;
  for(int i=0;i<k;i++){
   if(!v)return;
   v&=~rays[low(v)];
  }
 }
 ++prefix[r];
 for(int j=0;j<7;j++)if(!independent((q&releaseSet[j])|rest,5,j))return;
 rr=r;S0=rest;
 if(!waste)q&=~paired;
 search(rest,q,want,waste);
}
bool readyR[6];
// Extend a residual clique. q contains available cells on new secants.
void grow(int k,M rest,M q,M opts,M used){
 while(opts){
  int x=low(opts);opts&=opts-1;
  M u=q,v=opts&comp[x],t=used;
  for(int j=0;j<k;j++){
   M b=lines[x][R[j]];
   u&=~b;v&=~b;t|=b&P;
  }
  if(fewer(u,16-hi))continue;
  if(pop(unmet&~t)>hi*(hi-1)/2-k*(k+1)/2)continue;
  R[k]=x;
  if(readyR[k+1])consider(k+1,rest|bit(x),u,t);
  if(k+1<hi&&v)grow(k+1,rest|bit(x),u,v,t);
 }
}
// Classify secant cells for one new set. Points with only three simple rays need an edge.
void examine(){
 trials++;
 if(trials%10000000==0)fprintf(stderr,"trials %llu board %llu cliques %llu %llu %llu %llu prefixes %llu %llu %llu %llu nodes %llu %llu %llu %llu\n",trials,boards,cliq[2],cliq[3],cliq[4],cliq[5],prefix[2],prefix[3],prefix[4],prefix[5],nodes[2],nodes[3],nodes[4],nodes[5]);
 M one=0,two=0;for(int i=0;i<7;i++){
  releaseSet[i]=0;
  for(int j=0;j<i;j++){
   M u=lines[A[j]][A[i]];two|=one&u;one|=u;
   releaseSet[i]|=u;releaseSet[j]|=u;
  }
 }
 if(fewer(one,16-hi))return;
 for(int u=1;u<8;u++){
  M w=0;for(int i:A)w|=sym[u][i];
  if(w!=P&&((P^w)&(0-(P^w))&w))return;
 }
 unmet=0;int sum=0;
 for(int i=0;i<7;i++){
  releaseSet[i]&=~two;
  int k=0;
  for(int j=0;j<7;j++)k+=bool(lines[A[i]][A[j]]&releaseSet[i]);
  if(k<3)return;
  if(k==3)unmet|=bit(A[i]);
  sum+=k;
 }
 bool any=false;
 for(int r=lo;r<=hi;r++){
  int t=min(7,r*(r-1)/2);
  readyR[r]=(sum>=28-t&&pop(unmet)<=t&&pop(one)>=16-r);
  any|=readyR[r];
 }
 if(!any)return;
 boards++;
 paired=two;
 for(M u=two;u;u&=u-1)rays[low(u)]=0;
 for(int i=0;i<7;i++)for(int j=0;j<i;j++){
  M y=lines[A[i]][A[j]]&~two;
  for(M u=y;u;u&=u-1)rays[low(u)]=y;
 }
 M outside=cells&~(one|P);
 for(M l=outside;l;l&=l-1){
  int i=low(l); rays[i]=0; M v=0;for(int j:A)v|=lines[i][j];comp[i]=v;
 }
 if(!unmet){grow(0,0,one,outside,0);return;}
 // Any deficient index must be supported by an edge in R.
 int i=low(unmet);
 for(M u=outside;u;){
  int a=low(u);u&=u-1;
  for(M v=u&lines[i][a];v;v&=v-1){
   int b=low(v);
   M q=one&~lines[a][b];
   R[0]=a;R[1]=b;M rest=bit(a)|bit(b);
   if(readyR[2])consider(2,rest,q,bit(i));
   if(hi>2)grow(2,rest,q,outside&comp[a]&comp[b]&~lines[a][b],bit(i));
  }
 }
}
// Orderly generation of seven new points, deferring full D4 comparisons to examine().
void walk(int k,M v){
 if(k==7){examine();return;}
 while(!fewer(v,7-k)){
  int p=low(v);v&=v-1;
  M u=v;
  if(k==0){
   for(int i=0;i<N;i++)for(int g=0;g<8;g++)if(sym[g][i]<bit(p))u&=~bit(i);
   bool good=true;for(int g=0;g<8;g++)if(sym[g][p]<bit(p))good=false;
   if(!good)continue;
  }
  for(int j=0;j<k;j++)u&=~lines[p][A[j]];
  A[k]=p;P|=bit(p);walk(k+1,u);P^=bit(p);
  if(k==0){fprintf(stderr,"first=%d trials=%llu boards=%llu nodes=%llu\n",p,trials,boards,nodes[2]+nodes[3]+nodes[4]+nodes[5]);fflush(stderr);}
 }
}
int main(int argc,char**argv){
 if(argc!=3)return 2;
 lo=atoi(argv[1]);hi=atoi(argv[2]);
 if(lo<2||hi>5||hi<lo)return 2;
 init();walk(0,cells);
 printf("trials=%llu boards=%llu\n",trials,boards);
 for(int i=lo;i<=hi;i++)printf("r=%d cliques=%llu prefixes=%llu nodes=%llu tests=%llu\n",i,cliq[i],prefix[i],nodes[i],tested[i]);
}
