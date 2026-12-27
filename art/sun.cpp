#include "../simulation/core/Atmosphere.hpp"
#include <iostream>

int main() {
    // June 21, 2026 is day 172. Madrid summer time is UTC+2.
    for (double hour : {5.5,12.,19.25}) {
        auto direction=UrbanX::sun(172,false,hour);
        if (!direction) return 1;
        std::cout<<hour<<" "<<direction->azimuth<<" "<<direction->altitude<<"\n";
    }
}
