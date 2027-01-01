#include "../simulation/core/PlazaDetour.hpp"
#include <cassert>
#include <fstream>
#include <iostream>
using namespace UrbanX;
int main() {
    Plaza plaza;
    PlazaRoutes routes;
    std::ifstream input("simulation/UrbanX/Content/UrbanXData/Plaza.uxpeople",std::ios::binary);
    std::string bytes((std::istreambuf_iterator<char>(input)),{});
    assert(plaza.load(bytes) && routes.build(plaza));
    PlazaDetour::Progress time{};
    time.fill(63*4);
    const PlazaVisitor visitor{-1700,-900,true};
    auto path=PlazaDetour::plan(routes,6,time,visitor);
    assert(path && path->resume>63);
    const auto& start=routes.at(6,63)->pose;
    PlazaDetour::Point prev{start.east,start.north};
    int diagonal=0;
    for (auto p:path->path) {
        assert(plazaGrid[PlazaDetour::index(p)]=='.');
        assert(PlazaDetour::distance(prev,p)<=25);
        assert(PlazaDetour::safe(prev,p,visitor));
        diagonal+=p.east!=prev.east && p.north!=prev.north;
        prev=p;
    }
    assert(diagonal>=4);
    // A visitor inside the turn prevents adding the curve. The runtime
    // still checks each original step before moving.
    PlazaDetour corner;
    corner.path={{-525,-500},{-500,-500},{-500,-475}};
    corner.roundCorners({-554,-446,true});
    assert(corner.path.size()==3);
    assert(prev.east==routes.at(6,path->resume)->pose.east && prev.north==-900);
    assert(!PlazaDetour::plan(routes,6,time,{}));
    assert(!PlazaDetour::plan(routes,6,time,{start.east,start.north,true}));
    assert(!PlazaDetour::plan(routes,6,time,{-2350,-900,true}));
    assert(!PlazaDetour::safe({-10,74.5},{10,74.5},{0,0,true}));
    std::cout<<path->path.size()<<" waypoints, rejoin at tick "<<path->resume<<"\n";
}
