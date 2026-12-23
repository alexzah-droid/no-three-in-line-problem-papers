#include <cstdio>
#include <cstdint>
#include <algorithm>
#include <random>
#include <cstdlib>
using namespace std;
using m=uint64_t;
constexpr int n=8,t=14;
m bit(int v){return m(1)<<v;}
int pc(m q){return __builtin_popcountll(q);}
int lb(m q){return __builtin_ctzll(q);}
m links[64][64], axis[16],maskA;
int A[7]; m proj[7][7],freeable[7],marks; int boards,tests;
bool line(int p,int q,int r){return (p/n-r/n)*(q%n-r%n)==(p%n-r%n)*(q/n-r/n);}
void init(){
 for(int i=0;i<64;i++){
 axis[i/n]|=bit(i);
 axis[8+i%n]|=bit(i);
 for(int j=0;j<64;j++)if(i!=j)
  for(int k=0;k<64;k++)if(i!=k&&j!=k&&line(i,j,k))links[i][j]|=bit(k);
 }
}
void print(m q){putchar('[');for(;q;q&=q-1)printf("(%d,%d),",lb(q)/8,lb(q)%8);puts("]");}
bool triple(int i,m S){
 m Q=S&freeable[i],B=maskA^bit(A[i]);
 if(pc(Q)<3)return false;
 for(m u=Q;u;){
 int a=lb(u);u&=u-1;
 for(m v=u;v;){
 int b=lb(v);v&=v-1;
 if(links[a][b]&B)continue;
 for(m w=v;w;w&=w-1){
 int c=lb(w);
 if((links[a][c]|links[b][c])&B)continue;
 return true;
 }}}
 return false;
}
void solve(m S,m Q,int t){
 if(!t){
 ++tests;
 for(int i=0;i<7;i++)if(!triple(i,S))return;
 printf("boards=%d tests=%d\n",boards,tests);
 print(maskA);print(S);exit(0);
 }
 if(pc(Q)<t)return;
 for(int i=0;i<7;i++)if(pc((Q|S)&freeable[i])<3)return;
 m T=0;int sm=99;
 for(int i=0;i<16;i++){
 m q=Q&axis[i];if(!q)continue;
 if(pc(q)<sm){sm=pc(q); T=q;}
 }
 if(!T)return;
 int c=lb(T);
 Q^=bit(c);
 m J=Q;
 for(m p=S;p;p&=p-1)J&=~links[c][lb(p)];
 solve(S|bit(c),J,t-1);
 solve(S,Q,t);
}
int main(int argc,char**argv){
 init(); mt19937 gen(913); int steps=argc<=1?2000000:atoi(argv[1]);
 for(int st=0;st<steps;st++){
 m q=~m(0);maskA=0;
 for(int i=0;i<7;i++){
 int a; do{a=gen()&63;}while(!(q&bit(a)));
 A[i]=a; q^=bit(a);
 for(int j=0;j<i;j++)q&=~links[a][A[j]];
 maskA|=bit(a);
 }
 m eligible=0,twice=0;
 for(int i=0;i<7;i++){
 freeable[i]=0;
 for(int j=0;j<i;j++){
 m v=links[A[i]][A[j]];
 twice|=eligible&v;
 eligible|=v;
 freeable[i]|=v;
 freeable[j]|=v;
 }}
 bool pass=pc(eligible)>=t;
 for(int i=0;i<7;i++){
 freeable[i]&=~twice;
 int p=0;for(int j=0;j<7;j++)p+=bool(links[A[i]][A[j]]&freeable[i]);
 pass&=p>=3;
 }
 if(!pass)continue;
 ++boards;
 solve(0,eligible,t);
 if((boards%10000)==0)fprintf(stderr,"boards %d step %d tests %d\n",boards,st,tests);
 }
}
