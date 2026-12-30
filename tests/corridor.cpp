// Offline coordinate probe. Never supplies input to the playable character.
#include "../simulation/core/World.hpp"
#include <cassert>
#include <iostream>
#include <vector>

int main() {
    using namespace UrbanX;
    std::vector<Local> nodes;
    Local p{0,0,0};
    while (std::cin >> p.east >> p.north) nodes.push_back(p);
    assert(std::cin.eof() && nodes.size()==29);
    auto clock = *Clock::create(50000);
    std::vector<Cell> visits;
    int samples=0;
    auto scan = [&](Local a, Local b) {
        const int n = int(std::ceil(std::hypot(b.east-a.east,b.north-a.north)/0.075));
        for (int i=1; i<=n; ++i) {
            const double t=double(i)/n;
            Local q{a.east+t*(b.east-a.east),a.north+t*(b.north-a.north),0};
            auto restored=fromEngine(toEngine(q));
            assert(std::hypot(restored.east-q.east,restored.north-q.north)<1e-9);
            auto owner=cell(restored,64);
            assert(owner);
            if (visits.empty() || *owner!=visits.back()) visits.push_back(*owner);
            assert(clock.advance(50000));
            ++samples;
        }
    };
    for (size_t i=1;i<nodes.size();++i) scan(nodes[i-1],nodes[i]);
    for (size_t i=nodes.size()-1;i>0;--i) scan(nodes[i],nodes[i-1]);
    assert(visits.size()==23 && visits.front()==Cell(-3,-3) && visits[11]==Cell(-8,-5));
    assert(std::equal(visits.begin(),visits.end(),visits.rbegin()));
    assert(clock.tick()==samples);
    for (auto c : visits) std::cout << c.first << " " << c.second << "\n";
    std::cerr << samples << " samples\n";
}
