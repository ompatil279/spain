#pragma once
#include "Exploration.hpp"
#include <iomanip>
#include <locale>
#include <sstream>
#include <string>

namespace UrbanX {
inline std::string saveShot(const Shot& shot) {
    if (!shot.valid()) return {};
    std::ostringstream out;
    out.imbue(std::locale::classic());
    out << "Girona-v1-cm " << std::setprecision(17) << shot.north << ' ' << shot.east
        << ' ' << shot.up << ' ' << shot.pitch << ' ' << shot.yaw << ' ' << shot.fov;
    return out.str();
}
inline bool loadShot(const std::string& input, Shot& shot) {
    if (input.size()>256) return false;
    std::istringstream in(input);
    in.imbue(std::locale::classic());
    std::string version, extra;
    Shot s{};
    if (!(in >> version >> s.north >> s.east >> s.up >> s.pitch >> s.yaw >> s.fov)
        || version!="Girona-v1-cm" || !s.valid() || (in >> extra)) return false;
    shot=s;
    return true;
}
}
