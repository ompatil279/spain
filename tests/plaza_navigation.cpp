#include "../simulation/core/PlazaCrowd.hpp"
#include <cassert>
#include <fstream>
#include <iostream>

using namespace UrbanX;

int main() {
    Plaza plaza;
    PlazaRoutes routes;
    PlazaCrowd crowd,batched;
    std::ifstream input("simulation/UrbanX/Content/UrbanXData/Plaza.uxpeople",std::ios::binary);
    std::string bytes((std::istreambuf_iterator<char>(input)),{});
    assert(plaza.load(bytes) && routes.build(plaza));
    const PlazaVisitor fixed{-1700,-900,true};
    Pose prev,mid;
    bool left=false,arrived=false;
    for (int frame=0;frame<=1200;++frame) {
        const int t=frame/4;
        auto f=crowd.sample(routes,t,(frame%4)*.25,fixed);
        assert(f.get(6));
        const Pose p=*f.get(6);
        assert(std::hypot(p.east+1700,p.north+900)>=75);
        if (frame>0) {
            const double d=std::hypot(p.east-prev.east,p.north-prev.north);
            assert(d<=1.7 && std::abs(p.distance-prev.distance-d)<1e-7);
            assert(p.east<=prev.east);
        }
        for (const auto& q:f.actors) if (q.id!=6)
            assert(std::hypot(p.east-q.east,p.north-q.north)>=60);
        if (frame%40==0) {
            auto b=batched.sample(routes,t,0,fixed);
            assert(b.get(6) && b.get(6)->north==p.north && b.get(6)->east==p.east);
        }
        if (frame==600) mid=p;
        left|=std::abs(p.north+900)>=75;
        arrived|=p.flags && p.east==-2350 && p.north==-900;
        prev=p;
    }
    assert(left && arrived);
    auto rewind=crowd.sample(routes,150,0,fixed);
    assert(rewind.get(6)->distance==mid.distance && rewind.get(6)->north==mid.north);
    const PlazaVisitor second{mid.east-75,mid.north,true};
    auto pause=crowd.sample(routes,175,0,second);
    assert(pause.get(6)->distance==mid.distance);
    auto resumed=crowd.sample(routes,176,0,fixed);
    assert(resumed.get(6)->distance>mid.distance);
    crowd.reset();
    for (int t=0;t<=300;++t) {
        auto f=crowd.sample(routes,t,0,{-2350,-900,true});
        assert(f.get(6) && f.get(6)->east>=-2275 && f.get(6)->north==-900);
    }
    auto end=crowd.sample(routes,340,0);
    assert(end.get(6) && end.get(6)->flags);
    std::cout<<"Plaza detour, stride, peer clearance, seek, interruption and blocked goal passed\n";
}
