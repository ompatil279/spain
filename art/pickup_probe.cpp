#include "../simulation/core/Pickup.hpp"
#include <iostream>
int main() {
    using namespace UrbanX;
    for (auto c : {Counter::Cafe,Counter::Books})
        for (auto p : pickupParts(c))
            std::cout << (c==Counter::Cafe ? "cafe" : "books") << ',' << p.round << ','
                      << p.x << ',' << p.y << ',' << p.z+pickupLift(c) << ','
                      << p.width << ',' << p.depth << ',' << p.height << ','
                      << p.red << ',' << p.green << ',' << p.blue << '\n';
}
