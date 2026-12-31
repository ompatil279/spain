#pragma once
#include "Shop.hpp"
#include <array>

namespace UrbanX {
// Centimetres from the counter centre. Positive Y points toward the customer.
// Z is measured from the top of the solid counter block.
struct PickupPart {
    bool round;
    double x,y,z, width,depth,height;
    double red,green,blue;
};
using PickupModel=std::array<PickupPart,6>;

inline constexpr PickupModel coffee{{
    {true,-43,22,.5, 17,17,1, .06,.18,.16},
    {true,-43,22,7, 9,9,12, .96,.86,.64},
    {true,-43,22,7, 9.3,9.3,6, .04,.27,.23},
    {true,-43,22,13.5, 10,10,1, .04,.05,.06},
    {true,-43,22,14.4, 9,9,.8, .07,.08,.09},
    {false,-43,25,14.9, 2.5,.8,.2, .01,.01,.01}
}};
inline constexpr PickupModel book{{
    {false,-32,13,.25, 19,26,.5, .03,.15,.32},
    {false,-32,13,2, 18,25,3, .92,.84,.62},
    {false,-32,13,3.75, 19,26,.5, .03,.15,.32},
    {false,-41.25,13,2, .5,26,3, .03,.15,.32},
    {false,-32,9,4.1, 14,1,.2, .95,.54,.10},
    {false,-32,16,4.1, 9,9,.2, .15,.55,.48}
}};
inline constexpr const PickupModel& pickupParts(Counter c) {
    return c==Counter::Cafe ? coffee : book;
}
inline constexpr double pickupLift(Counter c) {
    return c==Counter::Cafe ? 45. : 0.; // Glass case and stone worktop.
}
inline constexpr bool showPickup(Service state) { return state==Service::Ready; }
}
