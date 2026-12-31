#include "../simulation/core/Pickup.hpp"
#include <cassert>
#include <cmath>

int main() {
    using namespace UrbanX;
    Shops orders;
    for (auto c : {Counter::Cafe,Counter::Books}) {
        for (auto p : pickupParts(c)) {
            assert(p.width>0 && p.depth>0 && p.height>0);
            assert(std::abs(p.x)+p.width/2<62 && std::abs(p.y)+p.depth/2<33);
            assert(p.z>=p.height/2);
        }
        const int end=Shops::duration(c)+5;
        auto visible=[&](int t,int m=600){return showPickup(orders.status(c,t,m));};
        assert(!visible(0) && orders.use(c,5,600,false));
        assert(!visible(end-1) && visible(end));
        assert(!visible(end,1200) && visible(end,600));
        assert(!orders.use(c,end,600,true) && visible(end));
        assert(orders.use(c,end+1,600,false) && !visible(end+1));
        orders.rewind(end);
        assert(visible(end));
        orders.rewind(0);
        assert(!visible(end));
    }
}
