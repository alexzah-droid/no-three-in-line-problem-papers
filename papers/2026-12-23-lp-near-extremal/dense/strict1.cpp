#include <cstdio>
#include <cstdint>
#include <cstdlib>
#include <algorithm>
using namespace std;
using m=__uint128_t;
constexpr int n=9, M=n*n;
m bit(int v){return m(1)<<v;}
int pc(m q){return __builtin_popcountll(q)+__builtin_popcountll(q>>64);}
int lb(m q){uint64_t t=q;return t?__builtin_ctzll(t):64+__builtin_ctzll(q>>64);}
m links[M][M], axis[2*n],maskA,all=bit(M)-1,image[M][8];
int A[7]; m available[7],equiv[M], R, orb[M];
long long boards,tests,trials,nodes,pres,good14;
bool line(int p,int q,int r){return (p/n-r/n)*(q%n-r%n)==(p%n-r%n)*(q/n-r/n);}
void init(){
 for(int i=0;i<M;i++){
 axis[i/n]|=bit(i);
 axis[n+i%n]|=bit(i);
 int a=i/n,b=i%n;
 for(int k=0;k<8;k++){
 int x=k&1?n-1-a:a,y=k&2?n-1-b:b;
 if(k&4)swap(x,y);
 image[i][k]=bit(x*n+y);
 orb[i]|=image[i][k];
 }
 for(int j=0;j<M;j++)if(i!=j)
  for(int k=0;k<M;k++)if(i!=k&&j!=k&&line(i,j,k))links[i][j]|=bit(k);
 }
}
void print(m q){putchar('[');for(;q;q&=q-1)printf("(%d,%d),",lb(q)/n,lb(q)%n);puts("]");}
bool keep(m B,m Q,int t){
 if(!t)return true;
 while(pc(Q)>=t){
 int a=lb(Q);
 Q&=Q-1;
 m T=Q;
 for(m u=B;u&&T;u&=u-1)T&=~links[a][lb(u)];
 if(keep(B|bit(a),T,t-1))return true;
 }
 return false;
}
void solve(m S,m Q,m final,int t){
 ++nodes;
 if(pc(Q)<t||pc(final)<=t)return;
 int d=0;
 for(int i=0;i<7;i++){
 int u=pc((Q|S)&available[i]);
 if(u<3)return;
 d+=(u==3);
 }
 if(d>2)return;
 if(!t){
 ++good14;
 for(;final;final&=final-1){
 m whole=S|bit(lb(final));++tests;
 int i=0;
 for(;i<7;i++)if(!keep(maskA^bit(A[i]),(whole&available[i])|R,5))break;
 if(i==7){
 printf("solution r=1 n=%d\n",n);
 print(maskA);print(whole);exit(0);
 }}
 return;
 }
 m T=0;int sm=99,need[2]={0,0};
 for(int i=0;i<2*n;i++){
 m q=Q&axis[i];if(!q)continue;
 int left=2-pc(S&axis[i]);
 int a=pc(q);
 need[i>=n]+=min(left,a);
 if(a<sm){sm=a; T=q;}
 }
 if(!T||need[0]<t||need[1]<t)return;
 int c=lb(T);
 Q^=bit(c);
 m J=final^bit(c);
 for(m p=S;p;p&=p-1)J&=~links[c][lb(p)];
 solve(S|bit(c),J&Q&~equiv[c],J,t-1);
 solve(S,Q,final,t);
}
void ready(m empty,m Q,m E){
 ++boards;
 for(;empty;empty&=empty-1){
 int r=lb(empty);R=bit(r);
 m T=Q;
 for(int a:A)T&=~links[r][a];
 if(pc(T)<14)continue;
 bool pass=true;
 for(int i=0;i<7;i++){
 if(pc(T&available[i])<4){pass=false;break;}
 int p=0;for(int j=0;j<7;j++)p+=bool(links[A[i]][A[j]]&available[i]&T);
 if(p<4){pass=false;break;}
 }
 if(!pass)continue;
 ++pres;
 solve(R,T,E,14);
 }
}
void board(){
 ++trials;
 m eligible=0,twice=0;
 for(int i=0;i<7;i++){
 available[i]=0;
 for(int j=0;j<i;j++){
 m v=links[A[i]][A[j]];
 twice|=eligible&v;
 eligible|=v;
 available[i]|=v;
 available[j]|=v;
 }}
 if(pc(eligible)<15)return;
 for(int i=0;i<7;i++){
 available[i]&=~twice;
 int p=0;for(int j=0;j<7;j++)p+=bool(links[A[i]][A[j]]&available[i]);
 if(p<4)return;
 }
 for(int k=1;k<8;k++){
 m v=0;
 for(int i:A)v|=image[i][k];
 m diff=v^maskA;
 if(diff&&(v&bit(lb(diff))))return;
 }
 for(int i=0;i<7;i++)for(int j=0;j<i;j++){
 m v=links[A[i]][A[j]]&~twice;
 for(m u=v;u;u&=u-1)equiv[lb(u)]=v;
 }
 ready(all&~(eligible|maskA),eligible&~twice,eligible);
}
void walk(int k,m q,m S){
 if(k==7){maskA=S; board();return;}
 while(pc(q)>=7-k){
 int a=lb(q);q&=q-1;
 A[k]=a;
 m u=q;
 for(int i=0;i<k;i++)u&=~links[A[i]][a];
 walk(k+1,u,S|bit(a));
 }
}
int main(){
 init();
 for(int a=0;a<M;a++)if(lb(orb[a])==a){
 A[0]=a;
 m U=0;
 for(int c=a+1;c<M;c++)if(lb(orb[c])>=a)U|=bit(c);
 walk(1,U,bit(a));
 printf("first=%d trials=%lld boards=%lld residuals=%lld nodes=%lld good14=%lld tests=%lld\n",a,trials,boards,pres,nodes,good14,tests);
 fflush(stdout);
 }
 puts("exhausted n=9 r=1");
}
