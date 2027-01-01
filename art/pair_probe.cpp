#include "../tests/plaza_pair.hpp"
#include <iostream>
#include <iomanip>
#include <string_view>

int main(int argc,char** argv) {
    using namespace UrbanX;
    PlazaRoutes routes;
    if (!PilotPair::build(routes)) return 1;
    const bool delayed=argc==2 && std::string_view(argv[1])=="--delayed";
    if (!delayed && argc!=1) return 1;
    const PlazaVisitor player=delayed ? PlazaVisitor{-1590,-550,true} : PilotPair::visitor;
    PlazaCrowd crowd;
    std::cout<<std::setprecision(12)<<"tick,id,east,north,yaw,travel,player_east,player_north\n";
    for (int t=0;t<400;++t) {
        auto frame=crowd.sample(routes,t,0,player);
        for (auto& p:frame.actors)
            std::cout<<t<<','<<p.id<<','<<p.east<<','<<p.north<<','<<p.yaw<<','
                     <<p.distance<<','<<player.east<<','<<player.north<<'\n';
    }
}
