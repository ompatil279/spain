#include "../simulation/core/DetailBands.hpp"
#include "../simulation/core/Plaza.hpp"
#include "../simulation/core/Replay.hpp"
#include <cassert>
#include <fstream>
#include <iterator>

int main() {
    using namespace UrbanX;
    unsigned band=0;
    for (double d:{3000.,10000.,30000.,100000.}) {
        assert(detailBand(d*d-1)==band);
        ++band;
        assert(detailBand(d*d)==band);
    }
    assert(shortTurn(359,1)==2 && shortTurn(1,359)==-2);
    Replay r;
    for (int i=0;i<5;++i) {
        std::ifstream input("simulation/UrbanX/Content/UrbanXData/Traffic/"+std::to_string(i)+".uxtraffic",std::ios::binary);
        std::string part((std::istreambuf_iterator<char>(input)),{});
        auto n=r.size();
        assert(!r.append(part.substr(0,part.size()-1)) && r.size()==n);
        assert(r.append(part));
        assert(!r.append(part));
    }
    assert(r.size()==2803 && r.sample(0,0).actors.empty() && r.sample(2803,0).actors.empty());
    auto first=r.sample(1,0);
    assert(first.actors.size()==1 && first.actors[0].kind==9 && first.actors[0].east==-2729);
    unsigned poses=0;
    for (int i=1;i<=2803;++i) {
        auto a=r.sample(i,.5),b=r.sample(i,.5);
        assert(a.lights==b.lights && a.lights[0].size()==25 && a.lights[1].size()==14);
        poses+=a.actors.size();
        for (const auto& p:a.actors) {
            auto* again=b.get(p.id);
            assert(again && p.east==again->east && p.north==again->north && p.yaw==again->yaw);
            assert(p.yaw>=0 && p.yaw<360);
        }
    }
    assert(poses==27175 && r.sample(1,0).lights==first.lights);
    Replay coupled;
    unsigned seen=0;
    for (int i=0;i<4;++i) {
        std::ifstream f("simulation/UrbanX/Content/UrbanXData/Protected/"+std::to_string(i)+".uxtraffic",std::ios::binary);
        std::string bytes((std::istreambuf_iterator<char>(f)),{});
        assert(coupled.append(bytes));
    }
    assert(coupled.size()==2196);
    for (int i=1;i<=2196;++i) {
        auto frame=coupled.sample(i,.25);
        for (auto& p:frame.actors) if (p.kind==10) {
            assert(p.id>=32 && p.id<52 && i<689);
            for (auto& controller:frame.lights) assert(controller.find_first_not_of('r')==std::string::npos);
            ++seen;
        }
    }
    assert(seen==5079);
    Replay unsafe;
    std::string invalid="1 G"+std::string(24,'r')+" "+std::string(14,'r')+" 1\n32 10 60 10 10 100 100 0\n";
    assert(!unsafe.append("UX11 1 1 "+std::to_string(checksum(invalid))+"\n"+invalid));
    assert(unsafe.size()==0);
    Plaza plaza;
    std::ifstream people("simulation/UrbanX/Content/UrbanXData/Plaza.uxpeople",std::ios::binary);
    std::string payload((std::istreambuf_iterator<char>(people)),{});
    assert(plaza.load(payload) && !plaza.load(payload.substr(1)));
    assert(plaza.sample(1200,0).actors.empty());
    unsigned count=0;
    for (int tick=0; tick<1200; ++tick) {
        Snapshot snap=plaza.sample(tick,0);
        for (const auto& x:snap.actors) {
            ++count;
            for (const auto& y:snap.actors)
                if (x.id!=y.id) assert(std::hypot(x.east-y.east,x.north-y.north)>60);
        }
    }
    assert(count==5064);
}
