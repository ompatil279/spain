#include "../simulation/core/Atmosphere.hpp"
#include <cassert>
int main() {
    using namespace UrbanX;
    auto noon=*sun(172,false,12);
    assert(noon.altitude>71 && noon.altitude<73);
    assert(noon.azimuth>179 && noon.azimuth<190);
    assert(sun(355,false,12)->altitude<26);
    assert(sun(172,false,5.5)->altitude>0 && sun(355,false,6.5)->altitude<0);
    assert(sun(172,false,0)->altitude<0);
    assert(!sun(366,false,12) && sun(366,true,12) && !sun(1,true,NAN));
    WeatherTrack track;
    assert(!track.change(-1,1) && !track.change(0,5));
    for (unsigned i=1;i<=4;++i) {
        assert(track.change(i*300,i));
        assert(std::abs(track.sample(i*300+240).rain-Presets[i].rain)<.0001);
    }
    assert(track.sample(0).rain==0);
    auto heavy=track.sample(3000);
    assert(heavy.wet>.8 && heavy.rain==18);
    assert(track.change(3000,0));
    assert(track.sample(3240).rain==0 && track.sample(3240).wet>.7);
    assert(track.sample(55000).wet<.01);
    assert(track.sample(3000).wet==heavy.wet);
    assert(track.change(100,1) && track.sample(3000).rain==0);
}
