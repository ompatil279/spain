// Export the exact shared employee skeleton for offline review and QA.
#include "../simulation/core/ShopStaff.hpp"
#include <iostream>
int main() {
    using namespace UrbanX;
    for (auto c:{Counter::Cafe,Counter::Books}) {
        const auto pose=staffPose(c,Service::Preparing,20,.5);
        for (const auto& s : staffSegments(pose))
            std::cout << (c==Counter::Cafe ? "cafe" : "books") << ',' << s.a.x << ',' << s.a.y << ',' << s.a.z << ','
                      << s.b.x << ',' << s.b.y << ',' << s.b.z << ',' << s.radius << '\n';
    }
}
