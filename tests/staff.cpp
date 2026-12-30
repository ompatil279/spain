#include "../simulation/core/ShopStaff.hpp"
#include "../simulation/core/SimulationClock.hpp"
#include <cassert>
#include <limits>
#include <iostream>

int main() {
    using namespace UrbanX;
    constexpr auto cafe=Counter::Cafe, books=Counter::Books;
    assert(!staffPose(cafe,Service::Closed,0,0).visible);
    assert(!staffPose(cafe,Service::Available,-1,0).visible);
    assert(!staffPose(cafe,Service::Available,1,1).visible);
    assert(!staffPose(cafe,Service::Available,1,std::numeric_limits<double>::quiet_NaN()).visible);
    auto p=staffPose(cafe,Service::Preparing,20,.5);
    auto q=staffPose(cafe,Service::Preparing,100,.5);
    assert(p.visible && p.hand[0].x==q.hand[0].x);
    assert(p.hand[0].x!=staffPose(books,Service::Preparing,20,.5).hand[0].x);
    for (auto c:{cafe,books}) for (auto state:{Service::Available,Service::Preparing,Service::Ready,Service::Collected})
        for (int t=0;t<160;++t) {
            auto pose=staffPose(c,state,t,.5);
            assert(pose.visible);
            const auto segments=staffSegments(pose);
            assert(segments.size()==13 && segments[1].b.z==166);
            assert(segments[5].b.z==5 && segments[10].b.z==5);
            assert(segments[7].b.x==pose.hand[0].x && segments[12].b.x==pose.hand[1].x);
            for (unsigned side=0;side<2;++side) {
                auto e=pose.elbow[side], h=pose.hand[side];
                assert(std::hypot(e.x-3,e.y-(side?18:-18),e.z-135)<35);
                assert(std::hypot(h.x-e.x,h.y-e.y,h.z-e.z)<32);
                assert(std::abs(h.y)<=30 && h.x<=45 && h.z>=80 && h.z<=145);
            }
        }
    SimulationClock clock;
    assert(clock.update(1.025));
    auto a=staffPose(cafe,Service::Preparing,clock.tick(),clock.blend());
    clock.toggle();
    assert(clock.update(8.5));
    auto b=staffPose(cafe,Service::Preparing,clock.tick(),clock.blend());
    assert(a.hand[0].x==b.hand[0].x);
    assert(clock.seek(20));
    assert(staffPose(cafe,Service::Preparing,clock.tick(),0).hand[0].x==staffPose(cafe,Service::Preparing,20,0).hand[0].x);
    std::cout<<"staff pose checks passed\n";
}
