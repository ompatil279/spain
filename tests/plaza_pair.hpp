#pragma once
#include "../simulation/core/PlazaCrowd.hpp"

// Two synthetic walkers on parallel tracks in the pilot plaza. The
// stationary visitor blocks both tracks, leaving room on either side.
namespace PilotPair {
inline constexpr UrbanX::PlazaVisitor visitor{-1590,-500,true};

inline bool build(UrbanX::PlazaRoutes& routes) {
    std::string rows;
    for (int frame=0;frame<=50;++frame) {
        for (int id:{3,4}) {
            rows+=std::to_string(frame)+" "+std::to_string(id)+" "+
                  std::to_string(-2100+20*frame)+(id==3 ? " -550" : " -450")+" 9000 0\n";
        }
    }
    UrbanX::Plaza plaza;
    return plaza.load("UXP1 300 "+std::to_string(UrbanX::checksum(rows))+"\n"+rows) &&
           routes.build(plaza);
}
}
