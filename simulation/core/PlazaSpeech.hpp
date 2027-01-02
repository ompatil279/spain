#pragma once
#include "PlazaDialogue.hpp"
#include "Soundscape.hpp"

namespace UrbanX {

// One signed 16-bit mono bank. Each turn occupies exactly its simulation
// duration, excluding gaps. Interruptions therefore resume by sample index.
class PlazaSpeech {
    std::vector<std::int16_t> samples;
public:
    static constexpr int perTick=AudioHz/20;
    static constexpr int length() {
        int ticks=0;
        for (auto& line:bookshop) ticks+=line.duration;
        return perTick*ticks;
    }
    bool load(const std::vector<std::int16_t>& bank) {
        samples.clear();
        if (bank.size()!=length()) return false;
        samples=bank;
        return true;
    }
    static int start(const PlazaLine* active) {
        int index=0;
        for (const auto& line:bookshop) {
            if (&line==active) return index;
            index+=line.duration*perTick;
        }
        return -1;
    }
    static double gain(double distanceCm,bool blocked) {
        if (!(distanceCm>=0 && distanceCm<850)) return 0;
        const double falloff=std::clamp((850.-distanceCm)/700.,0.,1.);
        return falloff*falloff*(blocked ? .16 : 1.);
    }
    double sample(const PlazaLine* active,double frame) const {
        const int offset=start(active);
        if (samples.empty() || offset<0 || !(frame>=0 && frame<active->duration*perTick)) return 0;
        const auto i=int(frame);
        const double a=samples[offset+i];
        const double b=i+1<active->duration*perTick ? samples[offset+i+1] : 0.;
        return (a+(frame-i)*(b-a))/32768.;
    }
    // 50 ms energy window, relative to the speaking actor's own clock.
    double articulation(const PlazaLine* line,double tick) const {
        if (!line || !(tick>=0 && tick<line->duration)) return 0;
        double energy=0;
        for (int j=-perTick/2;j<perTick/2;j+=8) {
            const double x=sample(line,tick*perTick+j);
            energy+=x*x;
        }
        return std::clamp(std::sqrt(energy*8./perTick)*9.,0.,1.);
    }
};
}
