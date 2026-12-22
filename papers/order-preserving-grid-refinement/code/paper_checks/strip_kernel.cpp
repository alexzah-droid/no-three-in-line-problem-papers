// Optional one-chart kernel. Python squares and sums the returned integers.
#include <algorithm>
#include <cstdint>
#include <iostream>
#include <vector>
using I = std::int64_t;
using W = __int128_t;
constexpr I scale = 10000000000LL;
I floor_div(I a, I b) { return a/b-(a%b<0); }

int main() {
    std::ios::sync_with_stdio(false);
    I k,x,y,d,n;
    if (!(std::cin>>k>>x>>y>>d>>n) || k<1 || k>192 || d<1 || d>(1<<20)
        || n<1 || n>(1<<20) || x<0 || y<0 || x>=k*d || y>=k*d) return 2;
    std::vector<std::vector<I>> data(k,std::vector<I>(k));
    for(auto &row:data) for(auto &w:row)
        if (!(std::cin>>w) || w<0 || w>800000) return 2;
    for(I j=0;j<n;++j) {
        W sum=0;
        for(I i=0;i<k;++i) {
            const auto &row=data[i];
            I left=i*d-x-1, right=left+d+1;
            I lo=floor_div(y*n+j*left+std::min<I>(0,left),d*n);
            I hi=floor_div((y+1)*n+j*right+std::max<I>(0,right),d*n);
            if(hi<0 || lo>=k) continue;
            if(!j) {
                sum+=scale * *std::max_element(row.begin()+std::max<I>(0,lo),
                                                row.begin()+std::min(k,hi+1));
                continue;
            }
            I prev=lo<0?0:row[lo];
            sum+=scale*prev;
            for(I b=std::max<I>(0,lo+1);b<=std::min(k,hi);++b) {
                I next=b==k?0:row[b], delta=next-prev;
                prev=next;
                if(!delta) continue;
                I v=y+(delta>0)-b*d;
                I t=j+((v>=0)!=(delta>0));
                I den=d*t;
                I top=std::clamp<I>((right-(delta<0))*t+v*n,0,den);
                W num=W(delta)*scale*top;
                sum+=num/den+(num%den>0);
            }
        }
        if(sum<0) return 3;
        std::cout<<I(std::min<W>(sum,k*800000*scale))<<'\n';
    }
}
