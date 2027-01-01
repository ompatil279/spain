#include "../simulation/core/PlazaCrowd.hpp"
#include <chrono>
#include <fstream>
#include <string_view>
#include <iostream>

int main(int argc,char** argv) {
    using namespace UrbanX;
    Plaza plaza;
    PlazaRoutes routes;
    PlazaCrowd crowd;
    std::ifstream file("simulation/UrbanX/Content/UrbanXData/Plaza.uxpeople",std::ios::binary);
    std::string bytes((std::istreambuf_iterator<char>(file)),{});
    if (!plaza.load(bytes)) return 1;
    using Timer=std::chrono::steady_clock;
    const auto start=Timer::now();
    if (!routes.build(plaza)) return 1;
    if (argc==2 && std::string_view(argv[1])=="--benchmark") {
        const auto ready=Timer::now();
        size_t poses=0;
        constexpr int runs=100;
        for (int run=0;run<runs;++run) {
            crowd.reset();
            for (int t=0;t<1200;++t)
                poses+=crowd.sample(routes,t,.5,{-2180,540,t<=240}).actors.size();
        }
        const auto end=Timer::now();
        std::cout<<"index_ms "<<std::chrono::duration<double,std::milli>(ready-start).count()
                 <<" mean_sample_us "<<std::chrono::duration<double,std::micro>(end-ready).count()/(runs*1200)
                 <<" poses "<<poses<<'\n';
        return 0;
    }
    if (argc!=1) return 1;
    std::cout<<"tick,id,east,north,travel,player\n";
    for (int t=0;t<=340;++t) {
        const auto frame=crowd.sample(routes,t,0,{-2180,540,t<=240});
        for (const auto& p:frame.actors)
            std::cout<<t<<','<<p.id<<','<<p.east<<','<<p.north<<','<<p.distance<<','<<(t<=240)<<'\n';
    }
}
