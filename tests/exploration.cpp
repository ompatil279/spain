#include "../simulation/core/Exploration.hpp"
#include <cassert>
#include <initializer_list>
#include <limits>
using namespace UrbanX;
int main() {
    Access ready{false,true,true,true,true,true,true,true};
    for (int i=0;i<10;i++) for (int j=0;j<10;j++) {
        auto from=View(i), to=View(j);
        assert(allowed(from,to,ready));
        Access locked=ready;
        locked.tracing=true;
        assert(allowed(from,to,locked)==(i==j));
        bool ordinary=i!=2 && j!=2 && j!=7 && j!=8 && j!=4;
        assert(allowed(from,to,{})==(i==j || ordinary));
    }
    assert(!allowed(View::Walk,View::Count,ready));
    for (auto flag : {&Access::live,&Access::reserved,&Access::parked}) {
        auto a=ready;
        a.*flag=false;
        assert(!allowed(View::Walk,View::Drive,a));
    }
    for (auto flag : {&Access::parked,&Access::clearExit,&Access::released}) {
        auto a=ready;
        a.*flag=false;
        assert(!allowed(View::Drive,View::Walk,a));
    }
    assert(allowed(View::Person,View::Walk,{}));
    assert(stick(.14)==0 && stick(-1)==-1 && stick(.5)>0 && stick(.5)<.5);
    Shot shot{100,-200,160,2,90,75};
    assert(shot.valid());
    shot.up=std::numeric_limits<double>::quiet_NaN();
    assert(!shot.valid() && !stick(shot.up));
    shot.up=160;
    shot.north=19200;
    assert(!shot.valid());
}
