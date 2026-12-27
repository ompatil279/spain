#include "../simulation/core/World.hpp"
#include <cassert>

int main() {
    using namespace UrbanX;
    assert(!Clock::create(0));
    auto steady = *Clock::create(50000);
    auto irregular = steady;
    for (int i=0; i<600; ++i) assert(steady.advance(10000));
    for (int i=0; i<60; ++i) {
        assert(irregular.advance(16789));
        assert(irregular.advance(83211));
    }
    assert(steady.tick()==120 && irregular.tick()==steady.tick());
    assert(irregular.advance(25000));
    irregular.pause(true);
    assert(irregular.advance(900000));
    assert(irregular.tick()==120 && irregular.blend()==0.5);
    assert(!irregular.advance(-1) && !irregular.seek(INT64_MAX));
    assert(!movement(0,2,0) && !cell({0,0,0},0));
    assert(movement(0,0,1)->east==1 && movement(90,1,0)->east==1);
    auto diagonal = *movement(45,1,1);
    assert(std::abs(std::hypot(diagonal.east,diagonal.north)-1)<1e-10);
    // Flat synthetic fixture only. Simulate movement accepted by collision.
    Local player{1,1,1.7};
    const auto home = cell(player,64);
    for (int dir : {-1,1}) {
        for (int i=0; i<1000; ++i) {
            const Local input = *movement(0,0,dir);
            auto pose = toEngine(player);
            pose.y += input.east*7.5;
            player = fromEngine(pose);
            assert(steady.advance(50000));
        }
        if (dir<0) assert(cell(player,64)->first==-2);
    }
    assert(cell(player,64)==home && std::abs(player.east-1)<1e-8 && steady.tick()==2120);
    assert(steady.seek(13) && steady.tick()==13 && steady.blend()==0 && cell(player,64)==home);
}
