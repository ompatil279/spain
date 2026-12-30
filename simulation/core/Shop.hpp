#pragma once
#include <array>
#include <cstdint>

namespace UrbanX {
enum class Counter { Cafe, Books };
enum class Service { Closed, Available, Preparing, Ready, Collected };

// One order per counter per visit to this world. State belongs to the world,
// so changing camera, walking away or unloading a mesh cannot cancel an order.
class Shops {
    struct Order {
        std::int64_t placed = -1;
        std::int64_t picked = -1;
    };
    std::array<Order,2> orders{};
    static constexpr unsigned index(Counter c) { return c==Counter::Cafe ? 0 : 1; }
public:
    static constexpr int duration(Counter c) { return c==Counter::Cafe ? 120 : 40; }

    Service status(Counter c, std::int64_t tick, int minute) const {
        const auto& order = orders[index(c)];
        if (order.picked>=0 && order.picked<=tick) return Service::Collected;
        // Authored June pilot schedule, in local minutes after midnight.
        const int start = c==Counter::Cafe ? 420 : 540;
        if (tick<0 || minute<start || minute>=1200) return Service::Closed;
        if (order.placed<0 || tick<order.placed) return Service::Available;
        return tick-order.placed<duration(c) ? Service::Preparing : Service::Ready;
    }

    bool use(Counter c, std::int64_t tick, int minute, bool frozen) {
        if (frozen) return false;
        auto& order = orders[index(c)];
        switch (status(c,tick,minute)) {
            case Service::Available: order={tick,-1}; return true;
            case Service::Ready: order.picked=tick; return true;
            default: return false;
        }
    }

    // Seeking backwards discards events strictly after the destination.
    void rewind(std::int64_t tick) {
        for (auto& order : orders) {
            if (order.placed>tick) order={};
            else if (order.picked>tick) order.picked=-1;
        }
    }
};
}
