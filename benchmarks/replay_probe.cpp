// Portable CPU probe. Does not measure UE, rendering or wall-clock gameplay.
#include "../simulation/core/Replay.hpp"
#include "../simulation/core/DetailBands.hpp"
#include <algorithm>
#include <array>
#include <chrono>
#include <fstream>
#include <iostream>
#include <iterator>

using Clock = std::chrono::steady_clock;
int main() {
    std::array<std::string,5> chunks;
    for (unsigned i=0; i<chunks.size(); ++i) {
        std::ifstream f("simulation/UrbanX/Content/UrbanXData/Traffic/"+std::to_string(i)+".uxtraffic",
                        std::ios::binary);
        if (!f) return 1;
        chunks[i].assign(std::istreambuf_iterator<char>(f), {});
    }
    for (int run=0; run<=3; ++run) {
        UrbanX::Replay replay;
        auto begin=Clock::now();
        for (const auto& chunk:chunks) if (!replay.append(chunk)) return 2;
        const double decode=std::chrono::duration<double,std::milli>(Clock::now()-begin).count();
        if (replay.size()!=2803) return 3;
        std::array<unsigned,5> bands{};
        std::vector<double> samples;
        samples.reserve(replay.size());
        unsigned poses=0;
        for (int tick=1; tick<=2803; ++tick) {
            auto start=Clock::now();
            auto snap=replay.sample(tick,.5);
            samples.push_back(std::chrono::duration<double,std::nano>(Clock::now()-start).count());
            for (const auto& actor:snap.actors) {
                double e=actor.east, n=actor.north;
                ++bands[UrbanX::detailBand(e*e+n*n)];
                ++poses;
            }
        }
        if (poses!=27175) return 4;
        std::sort(samples.begin(),samples.end());
        auto percentile=[&](unsigned pct){ return samples[(samples.size()*pct+99)/100-1]; };
        if (run) {
            std::cout << run << ',' << decode << ',' << percentile(50) << ',' << percentile(95)
                      << ',' << percentile(99);
            for (auto n:bands) std::cout << ',' << n;
            std::cout << '\n';
        }
    }
}
