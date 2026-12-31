// CSV trace for the offline doorway regression. Units are ticks and cm.
#include "../simulation/core/QueueClearance.hpp"
#include <iostream>

#include <string_view>

int main(int argc,char** argv) {
    if (argc>2 || (argc==2 && std::string_view(argv[1])!="--bypass")) return 1;
    const bool bypass=argc==2;
    using namespace UrbanX;
    QueueClearance shop;
    std::cout<<"tick,x,y,blocked,waited\n";
    for (int i=0;i<=132;++i) {
        const bool blocked=bypass || i<=60;
        const auto state=shop.sample(Counter::Cafe,i,0,600,
            blocked ? std::vector<Bystander>{bypass ? Bystander{-55,162} : Bystander{-108,315}} : std::vector<Bystander>{});
        const auto& p=state.people[0];
        std::cout<<i<<','<<p.x<<','<<p.y<<','<<blocked<<','<<shop.waited()<<'\n';
    }
}
