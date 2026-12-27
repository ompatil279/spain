#include "../simulation/core/Replay.hpp"
#include <cassert>
#include <fstream>
#include <iterator>

int main() {
    using namespace UrbanX;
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
}
