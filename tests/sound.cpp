#include "../simulation/core/Soundscape.hpp"
#include <cassert>
#include <fstream>
#include <iostream>

int main(int argc,char** argv) {
    using namespace UrbanX;
    Soundscape engine;
    assert(!engine.load({}));
    std::vector<std::int16_t> source(LoopSamples);
    for (int i=0;i<2;++i) {
        std::ifstream in("simulation/UrbanX/Content/UrbanXData/Square"+std::to_string(i)+".uxpcm",std::ios::binary);
        in.read(reinterpret_cast<char*>(source.data()+i*LoopSamples/2),LoopSamples);
        assert(in.gcount()==LoopSamples);
    }
    assert(engine.load(source));
    assert(std::abs(int(source.front())-source.back())<512);
    std::ofstream raw;
    if (argc>1) raw.open(argv[1],std::ios::binary);
    Listener scene;
    double peak=0,power=0;
    for (int s=0;s<AudioHz*24;++s) {
        double t=double(s)/AudioHz;
        scene.roof=t>=8 && t<16;
        scene.cafeMetres=std::abs(t-12)*1.3;
        scene.vehicleMetres=std::hypot(3.,(t-4)*8);
        scene.vehicleSpeed=8;
        scene.radialSpeed=64*(t-4)/scene.vehicleMetres;
        scene.occluded=scene.roof>.5;
        scene.paving=!scene.occluded;
        if (s%8000==0) engine.step();
        auto sample=engine.next(scene);
        peak=std::max(peak,std::abs(sample.total()));
        power+=sample.total()*sample.total();
        if (argc>1) for (double v:{sample.bed,sample.motion,sample.total()}) {
            auto value=static_cast<std::int16_t>(std::clamp(v,-1.,1.)*32767);
            raw.write(reinterpret_cast<char*>(&value),2);
        }
    }
    assert(peak<.95 && peak>.05);
    engine.seek(100);
    auto a=engine.next(scene);
    engine.seek(100);
    assert(engine.next(scene).total()==a.total());
    std::cout<<"Peak "<<peak<<" RMS "<<std::sqrt(power/(24*AudioHz))<<"\n";
}
