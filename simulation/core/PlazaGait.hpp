#pragma once
#include <algorithm>
#include <array>
#include <cmath>

namespace UrbanX {
struct FootPlacement {
    double forward=0, lift=0;
};

struct PlazaGait {
    std::array<FootPlacement,2> feet{};
    double hips=96;
    // At rest both soles settle. At cruising speed the stance foot moves
    // backward in local space by exactly the distance travelled by the root.
    static PlazaGait sample(double travel,int id,double weight) {
        PlazaGait result;
        const double w=std::clamp(weight,0.,1.);
        constexpr double pi=3.141592653589793;
        for (int i=0;i<2;++i) {
            const double phase=std::fmod(std::max(0.,travel)+60*((id+i)&1),120.);
            auto& foot=result.feet[i];
            if (phase<60) foot.forward=w*(30-phase);
            else {
                const double u=(phase-60)/60;
                // Match the stance velocity on both sides of the swing.
                foot.forward=w*(-30-60*u+120*u*u*(3-2*u));
                foot.lift=w*8*std::pow(std::sin(pi*u),2);
            }
        }
        result.hips=96-w*(6+3.5*std::cos(2*pi*travel/60));
        return result;
    }
    // Offset in cm from a supported root. Reject a different floor or
    // furniture instead of stretching a leg toward an unrelated surface.
    static double ground(double offset) {
        return std::isfinite(offset) && std::abs(offset)<=12 ? offset : 0.;
    }
    double pelvis(double left,double right) const {
        double height=hips;
        for (int i=0;i<2;++i) {
            const auto& foot=feet[i];
            const double ankle=7+foot.lift+ground(i==0 ? left : right);
            height=std::min(height,ankle+std::sqrt(90*90-1-foot.forward*foot.forward));
        }
        return height;
    }
};
}
