#pragma once

namespace UrbanX {
// Horizontal distance in centimetres. Profile only, never change simulation cadence.
inline unsigned detailBand(double squaredCm) {
    constexpr double edges[] = {3000.,10000.,30000.,100000.};
    for (unsigned i=0; i<4; ++i)
        if (squaredCm < edges[i]*edges[i]) return i;
    return 4;
}
}
