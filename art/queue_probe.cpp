#include "../simulation/core/ShopQueue.hpp"
#include <iostream>
int main() {
    using namespace UrbanX;
    for (auto shop:{Counter::Cafe,Counter::Books})
        for (int tick=0;tick<940;++tick) {
            auto frame=shopQueue(shop,tick,0,600);
            for (int i=0;i<2;++i) {
                auto p=frame.people[i];
                if (p.action!=Visit::Away)
                    std::cout<<(shop==Counter::Cafe?"cafe":"books")<<','<<tick<<','<<i<<','
                             <<p.x<<','<<p.y<<','<<int(p.action)<<'\n';
            }
        }
}
