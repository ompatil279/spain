#include "plaza_pair.hpp"
#include <cassert>
#include <fstream>
#include <iostream>
using namespace UrbanX;

static void concurrentDetours() {
    using namespace UrbanX;
    PlazaRoutes routes;
    assert(PilotPair::build(routes));
    PlazaCrowd crowd;
    int simultaneous=0;
    bool finished=false;
    for (int t=0;t<=400;++t) {
        const auto f=crowd.sample(routes,t,0,PilotPair::visitor);
        if (f.actors.empty()) break;
        auto a=f.get(3),b=f.get(4);
        assert(a && b);
        for (auto p:{a,b}) assert(std::hypot(p->east+1590,p->north+500)>=75);
        assert(std::hypot(a->east-b->east,a->north-b->north)>=60);
        if (a->north<-550 && b->north>-450) ++simultaneous;
        if (a->east==-1100 && b->east==-1100) finished=true;
    }
    std::cout<<simultaneous<<" concurrent detour ticks"<<std::endl;
    assert(simultaneous>10 && finished);
    PlazaDetour::Progress time{};
    time.fill(90*4);
    assert(PlazaDetour::plan(routes,3,time,PilotPair::visitor));
    PlazaDetour obstacle;
    obstacle.start={-1650,-640};
    obstacle.path={{-1650,-615}};
    PlazaDetour::Reservations active{};
    active[4]=&obstacle;
    assert(!PlazaDetour::plan(routes,3,time,PilotPair::visitor,active));
}

int main() {
    concurrentDetours();
    Plaza plaza;
    PlazaRoutes routes;
    std::ifstream file("simulation/UrbanX/Content/UrbanXData/Plaza.uxpeople",std::ios::binary);
    std::string data((std::istreambuf_iterator<char>(file)),{});
    assert(plaza.load(data) && routes.build(plaza));
    PlazaCrowd crowd;
    for (int t=0;t<1200;++t) {
        auto f=crowd.sample(routes,t,.5),base=plaza.sample(t,.5);
        assert(f.actors.size()==base.actors.size());
        for (auto& p:f.actors) {
            auto* q=base.get(p.id);
            assert(q && p.east==q->east && p.north==q->north);
        }
    }
    const PlazaVisitor player{-500,-600,true};
    crowd.reset();
    auto first=crowd.sample(routes,0,0,player);
    assert(first.get(0));
    bool slower=false,stopped=false,resumed=false;
    double prev=0;
    for (int t=1;t<=160;++t) {
        auto frame=crowd.sample(routes,t,0,t<=100 ? player : PlazaVisitor{});
        const auto& p=*frame.get(0);
        double speed=p.distance-prev;
        if (t<=100) {
            assert(std::hypot(p.east-player.east,p.north-player.north)>=75);
            slower|=speed>0 && speed<4;
            stopped|=speed==0;
        } else resumed|=speed>5;
        prev=p.distance;
    }
    assert(slower && stopped && resumed);
    auto rewind=crowd.sample(routes,80,0,player);
    PlazaCrowd batch;
    batch.sample(routes,0,0,player);
    auto b=batch.sample(routes,80,0,player);
    assert(b.get(0)->north==rewind.get(0)->north);
    // A delayed family member must hold the following walker outside
    // the shared path even when the follower is clear of the player.
    crowd.reset();
    Snapshot waiting;
    for (int t=0;t<=260;++t) {
        auto f=crowd.sample(routes,t,0,{-2180,540,t<=240});
        if (t==220) waiting=f;
        if (t==240 || t==260) for (int id:{3,4}) {
            assert(f.get(id) && waiting.get(id));
            if (t==240) assert(f.get(id)->distance==waiting.get(id)->distance);
            else assert(f.get(id)->distance>waiting.get(id)->distance+50);
        }
    }
    crowd.reset();
    assert(!crowd.sample(routes,0,0,{-500,-774,true}).get(0));
    assert(!crowd.sample(routes,30,0,{-500,-774,true}).get(0));
    assert(crowd.sample(routes,31,0).get(0));
    assert(crowd.sample(routes,31,1).actors.empty());
    assert(crowd.sample(routes,-1,0).actors.empty());
    assert(crowd.sample(routes,2000,0).actors.empty());
    int checks=0;
    for (int test=0;test<36;++test) {
        crowd.reset();
        for (int t=0;t<=1500;++t) {
            PlazaVisitor person{-2200.+(test%6)*340,-800.+(test/6)*310,t<400};
            auto f=crowd.sample(routes,t,.75,person);
            if (t==1500) assert(f.actors.empty());
            for (auto& p:f.actors) for (auto& q:f.actors) if (p.id<q.id) {
                assert(std::hypot(p.east-q.east,p.north-q.north)>=60-1e-8);
                ++checks;
            }
        }
    }
    std::cout<<checks<<" pair checks, recovery, rewind and baseline passed\n";
}
