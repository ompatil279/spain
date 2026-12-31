#pragma once
#include "ShopQueue.hpp"
#include <algorithm>
#include <vector>

namespace UrbanX {
struct Bystander { double x,y; }; // counter-local centimetres
inline constexpr double personalSpace=75.;

inline double segmentGap(Bystander a,Bystander b,Bystander point) {
    const double dx=b.x-a.x,dy=b.y-a.y,len2=dx*dx+dy*dy;
    const double t=len2==0 ? 0 : std::clamp(((point.x-a.x)*dx+(point.y-a.y)*dy)/len2,0.,1.);
    return std::hypot(point.x-a.x-t*dx,point.y-a.y-t*dy);
}

// The two Girona interiors share a clear rectangle. Keep centres at least
// 35 cm from solid fixtures and never extend this search into the doorway.
struct ShopBypass {
    int side=0; // signed count of 5 cm lateral steps
    int across=0;
    unsigned slot=0;
    int extra() const { return 2*std::abs(side); }

    static ShopBypass plan(const QueueFrame& from,const QueueFrame& to,
                           const std::vector<Bystander>& nearby) {
        for (unsigned i=0;i<2;++i) {
            const Customer& p=from.people[i];
            const Customer& q=to.people[i];
            if ((p.action!=Visit::Enter && p.action!=Visit::Leave) ||
                p.y!=q.y || p.x==q.x || q.action==Visit::Away) continue;
            const double end=p.action==Visit::Enter ? 22. : -108.;
            const int remaining=int(std::round((end-p.x)/(q.x-p.x)));
            if (remaining<1 || remaining>24) continue;
            const Customer& other=from.people[1-i];
            const Bystander a{p.x,p.y},d{end,p.y};
            for (int n=1;n<=38;++n) for (int sign:{1,-1}) {
                const double lane=p.y+5*n*sign;
                if (lane<70 || lane>260) continue;
                const Bystander b{p.x,lane},c{end,lane};
                auto clear=[&](Bystander person) {
                    return segmentGap(a,b,person)>=personalSpace &&
                           segmentGap(b,c,person)>=personalSpace &&
                           segmentGap(c,d,person)>=personalSpace;
                };
                if (other.action!=Visit::Away && !clear({other.x,other.y})) continue;
                if (std::all_of(nearby.begin(),nearby.end(),clear))
                    return {n*sign,remaining,i};
            }
        }
        return {};
    }
};
}
