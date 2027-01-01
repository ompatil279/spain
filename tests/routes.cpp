#include "../simulation/core/PlazaRoutes.hpp"
#include <cassert>
#include <fstream>
#include <iostream>

int main() {
    using namespace UrbanX;
    Plaza plaza;
    PlazaRoutes routes;
    assert(!routes.build(plaza));
    std::ifstream input("simulation/UrbanX/Content/UrbanXData/Plaza.uxpeople",std::ios::binary);
    std::string bytes((std::istreambuf_iterator<char>(input)),{});
    assert(plaza.load(bytes) && routes.build(plaza));
    int samples=0,gates=0;
    for (int t=0;t<1200;++t) {
        auto original=plaza.sample(t,.75);
        for (int id=0;id<12;++id) {
            Pose p;
            const Pose* ref=original.get(id);
            assert(routes.pose(id,t+.75,p)==bool(ref));
            if (!ref) continue;
            assert(p.east==ref->east && p.north==ref->north && p.flags==ref->flags);
            assert(std::abs(shortTurn(p.yaw,ref->yaw))<1e-8);
            assert(std::abs(p.distance-ref->distance)<1e-8);
            ++samples;
            for (int release:routes.at(id,t)->release) if (release) {
                assert(release<t);
                ++gates;
            }
        }
    }
    std::string bad="0 0 -300 0 0 0\n0 1 -330 0 0 0\n";
    assert(plaza.load("UXP1 300 "+std::to_string(checksum(bad))+"\n"+bad));
    assert(!routes.build(plaza) && routes.at(0,0)->pose.east==-500);
    assert(samples==5064 && gates>0 && !routes.at(-1,0) && !routes.at(12,0));
    std::cout<<samples<<" poses matched, "<<gates<<" path dependencies\n";
}
