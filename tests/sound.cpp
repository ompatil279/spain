#include "../simulation/core/Soundscape.hpp"
#include "../simulation/core/PlazaSpeech.hpp"
#include <cassert>
#include <fstream>
#include <iostream>

static void checkSpeech() {
    using namespace UrbanX;
    PlazaSpeech speech;
    std::ifstream stream("simulation/UrbanX/Content/UrbanXData/Bookshop.uxpcm",std::ios::binary);
    std::vector<std::int16_t> bytes(PlazaSpeech::length());
    stream.read(reinterpret_cast<char*>(bytes.data()),bytes.size()*2);
    assert(size_t(stream.gcount())==bytes.size()*2 && stream.peek()==EOF);
    assert(speech.load(bytes));
    int i=0;
    for (auto& line:bookshop) {
        assert(PlazaSpeech::start(&line)==i);
        assert(!speech.sample(&line,-1) && !speech.sample(&line,NAN));
        assert(!speech.sample(&line,line.duration*800));
        int voiced=0;
        for (int t=0;t<line.duration;++t) {
            auto motion=speech.articulation(&line,t);
            assert(motion>=0 && motion<=1);
            voiced+=motion>.15;
            for (int j=0;j<800;++j) {
                const double v=speech.sample(&line,t*800+j);
                assert(std::abs(v)<.75 && v==bytes[i++]/32768.);
            }
        }
        assert(voiced>line.duration/4);
    }
    assert(i==PlazaSpeech::length());
    assert(!speech.sample(nullptr,0) && !speech.sample(passing,34));
    assert(speech.gain(90,false)==1 && speech.gain(90,true)<.2);
    assert(speech.gain(850,false)==0 && speech.gain(NAN,false)==0);
    bytes.pop_back();
    assert(!speech.load(bytes) && speech.sample(bookshop,6700)==0);
    std::cout<<i<<" dialogue samples, activation, distance and truncated bank checks passed\n";
}

int main(int argc,char** argv) {
    checkSpeech();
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
