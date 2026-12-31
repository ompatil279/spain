// Export the exact shared employee skeleton for offline review and QA.
#include "../simulation/core/ShopStaff.hpp"
#include <iostream>
#include <string_view>
int main(int argc,char** argv) {
    using namespace UrbanX;
    const bool ready=argc==2 && std::string_view(argv[1])=="ready";
    const bool idle=argc==2 && std::string_view(argv[1])=="idle";
    for (auto c:{Counter::Cafe,Counter::Books}) {
        const auto pose=staffPose(c,idle ? Service::Available : ready ? Service::Ready : Service::Preparing,20,.5);
        for (const auto& s : staffSegments(pose))
            std::cout << (c==Counter::Cafe ? "cafe" : "books") << ',' << s.a.x << ',' << s.a.y << ',' << s.a.z << ','
                      << s.b.x << ',' << s.b.y << ',' << s.b.z << ',' << s.radius << '\n';
    }
}
