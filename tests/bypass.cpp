#include "../simulation/core/ShopBypass.hpp"
#include <cassert>
#include <iostream>

int main() {
    using namespace UrbanX;
    auto plan=[](int tick,std::vector<Bystander> people) {
        return ShopBypass::plan(shopQueue(Counter::Cafe,tick,0,600),
                                shopQueue(Counter::Cafe,tick+1,0,600),people);
    };
    assert(segmentGap({0,0},{10,0},{5,2})==2);
    assert(segmentGap({0,0},{0,0},{3,4})==5);
    auto enter=plan(38,{{-55,162}});
    assert(enter.side==4 && enter.across==24 && enter.slot==0);
    assert(plan(100,{{-55,162}}).slot==1);
    assert(plan(38,{{-55,162},{-40,270}}).side==0);
    assert(plan(38,{{22,218}}).side==0);
    assert(plan(8,{{-108,315}}).side==0);
    assert(plan(236,{{-43,55}}).side==4);
    assert(plan(236,{{-43,171}}).side==-4);
    assert(plan(236,{{-43,90}}).side==0); // waiting customer rules out upper lane
    std::cout<<"Interior bypass geometry and swept spacing passed\n";
}
