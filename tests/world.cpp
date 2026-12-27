#include "../simulation/core/World.hpp"
#include <cassert>

int main() {
    using namespace UrbanX;
    Clock steady(50000), irregular(50000);
    for (int i=0; i<600; ++i) steady.advance(10000);
    for (int i=0; i<60; ++i) {
        irregular.advance(16789);
        irregular.advance(83211);
    }
    assert(steady.tick()==120 && irregular.tick()==steady.tick());
    irregular.advance(25000);
    irregular.pause(true);
    irregular.advance(900000);
    assert(irregular.tick()==120 && irregular.blend()==0.5);
    Local player{0,0,0};
    const auto home = cell(player,64);
    for (auto pos : {Local{-0.01,0,0}, Local{-135,210,3}, Local{200,-128,1}, Local{0,0,0}}) {
        player = fromEngine(toEngine(pos));
        assert(std::abs(player.east-pos.east)<0.001 && player.north==pos.north && player.up==pos.up);
        if (pos.east<0) assert(cell(player,64).first<0);
        if (pos.east==200) assert(cell(player,64)==std::make_pair(3,-2));
    }
    assert(cell(player,64)==home);
    irregular.seek(13);
    assert(irregular.tick()==13 && irregular.blend()==0 && cell(player,64)==home);
    try { irregular.advance(-1); return 1; } catch (const std::out_of_range&) {}
}
