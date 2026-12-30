#pragma once
#include <array>
#include <cstdint>
#include <vector>

namespace UrbanX {
enum class Counter { Cafe, Books };
enum class Service { Closed, Available, Preparing, Ready, Collected };

// World-owned order history. A new order is allowed after a collection
// acknowledgement, with bounded history for long sessions and seeking.
class Shops {
    struct Order {
        std::int64_t placed;
        std::int64_t picked=-1;
    };
    std::array<std::vector<Order>,2> histories{};
    static constexpr unsigned index(Counter c) { return c==Counter::Cafe ? 0 : 1; }
    const Order* at(Counter c,std::int64_t tick) const {
        const auto& entries=histories[index(c)];
        for (auto i=entries.rbegin();i!=entries.rend();++i)
            if (i->placed<=tick) return &*i;
        return nullptr;
    }
public:
    static constexpr int duration(Counter c) { return c==Counter::Cafe ? 120 : 40; }
    static constexpr int acknowledgementTicks=600;
    static constexpr unsigned maxOrders=128;

    Service status(Counter c,std::int64_t tick,int minute) const {
        const auto* order=at(c,tick);
        if (order && order->picked>=0 && order->picked<=tick &&
            tick-order->picked<acknowledgementTicks) return Service::Collected;
        const int start=c==Counter::Cafe ? 420 : 540;
        if (tick<0 || minute<start || minute>=1200) return Service::Closed;
        if (!order) return Service::Available;
        if (order->picked>=0 && order->picked<=tick) {
            // A historic query must not count future orders against its budget.
            return histories[index(c)].size()==maxOrders &&
                order==&histories[index(c)].back() ? Service::Collected : Service::Available;
        }
        return tick-order->placed<duration(c) ? Service::Preparing : Service::Ready;
    }

    bool use(Counter c,std::int64_t tick,int minute,bool frozen) {
        if (frozen || tick<0) return false;
        auto& entries=histories[index(c)];
        if (!entries.empty() && (entries.back().placed>tick || entries.back().picked>tick))
            return false; // Call rewind before branching the simulation history.
        switch (status(c,tick,minute)) {
            case Service::Available:
                if (entries.size()>=maxOrders) return false;
                entries.push_back({tick,-1});
                return true;
            case Service::Ready: entries.back().picked=tick; return true;
            default: return false;
        }
    }

    unsigned completed(Counter c,std::int64_t tick) const {
        unsigned count=0;
        for (const auto& order:histories[index(c)])
            if (order.picked>=0 && order.picked<=tick) ++count;
        return count;
    }

    void rewind(std::int64_t tick) {
        for (auto& entries:histories) {
            while (!entries.empty() && entries.back().placed>tick) entries.pop_back();
            if (!entries.empty() && entries.back().picked>tick) entries.back().picked=-1;
        }
    }
};
}
