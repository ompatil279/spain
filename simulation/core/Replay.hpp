#pragma once
#include "City.hpp"
#include "WalkerAttention.hpp"
#include "PlazaDialogue.hpp"
#include <algorithm>
#include <array>
#include <cmath>
#include <string>

namespace UrbanX {
struct Pose {
    int id=0, kind=0, length=0, flags=0;
    double east=0, north=0, yaw=0, speed=0, distance=0, steering=0;
    double gaitWeight=0;
    WalkerAttention attention{};
    const PlazaLine* line=nullptr;
    int lineTick=0;
};

struct Snapshot {
    std::array<std::string,2> lights;
    std::vector<Pose> actors;

    const Pose* get(int id) const {
        for (const auto& p:actors) if (p.id==id) return &p;
        return nullptr;
    }
};

inline double shortTurn(double a,double b) {
    return std::remainder(b-a,360.);
}

class Replay {
    std::vector<Snapshot> frames;
    std::array<bool,64> ended{};
    bool signal(std::string_view& bytes,std::string& result,size_t size) const {
        if (bytes.size()<=size || bytes[size]!=' ' ||
            bytes.substr(0,size).find_first_not_of("rRyYgGoOu")!=std::string_view::npos) return false;
        result.assign(bytes.data(),size);
        bytes.remove_prefix(size+1);
        return true;
    }
public:
    size_t size() const {return frames.size();}
    bool append(std::string_view bytes) {
        unsigned start,count,crc;
        if (bytes.size()>1000000 || bytes.substr(0,5)!="UX11 ") return false;
        bytes.remove_prefix(5);
        if (!field(bytes,start,' ') || start!=frames.size()+1 || !field(bytes,count,' ') ||
            !count || count>600 || frames.size()+count>4800 ||
            !field(bytes,crc,'\n') || checksum(bytes)!=crc) return false;
        std::vector<Snapshot> pending;
        pending.reserve(count);
        auto gone = ended;
        for (unsigned i=0; i<count; ++i) {
            unsigned tick,n;
            Snapshot frame;
            if (!field(bytes,tick,' ') || tick!=start+i ||
                !signal(bytes,frame.lights[0],25) || !signal(bytes,frame.lights[1],14) ||
                !field(bytes,n,'\n') || n>gone.size()) return false;
            const Snapshot* prev = i ? &pending.back() : frames.empty()?nullptr:&frames.back();
            for (unsigned j=0; j<n; ++j) {
                Pose p;
                int e,x,h,v;
                if (!field(bytes,p.id,' ') || p.id<0 || p.id>=52 || gone[p.id] || frame.get(p.id) ||
                    !field(bytes,p.kind,' ') || p.kind<0 || p.kind>10 || (p.kind==10)!=(p.id>=32) ||
                    !field(bytes,p.length,' ') || p.length<(p.kind==10?60:100) || p.length>1500 ||
                    !field(bytes,e,' ') || e < -40000 || e>40000 ||
                    !field(bytes,x,' ') || x < -40000 || x>40000 ||
                    !field(bytes,h,' ') || h<0 || h>=36000 ||
                    !field(bytes,v,' ') || v<0 || v>1400 ||
                    !field(bytes,p.flags,'\n') || p.flags<0) return false;
                if (p.kind==10 && (p.length!=60 || v>180 ||
                    frame.lights[0].find_first_not_of('r')!=std::string::npos ||
                    frame.lights[1].find_first_not_of('r')!=std::string::npos)) return false;
                p.east=e; p.north=x; p.yaw=h*.01; p.speed=v;
                if (const Pose* old=prev?prev->get(p.id):nullptr) {
                    const auto ds=std::hypot(old->east-p.east,old->north-p.north);
                    if (ds>(p.kind==10 ? 11 : 87) || p.kind!=old->kind || p.length!=old->length) return false;
                    p.distance=old->distance+ds;
                    p.steering=std::clamp(shortTurn(old->yaw,p.yaw)*8.,-35.,35.);
                }
                frame.actors.push_back(p);
            }
            if (prev) for (const auto& p:prev->actors) if (!frame.get(p.id)) gone[p.id]=true;
            pending.push_back(std::move(frame));
        }
        if (!bytes.empty()) return false;
        ended=gone;
        for (auto& f:pending) frames.push_back(std::move(f));
        return true;
    }

    // Each SUMO frame is the state after its numbered step. Never anticipate births.
    Snapshot sample(std::int64_t tick,double blend) const {
        if (tick<1 || tick>static_cast<std::int64_t>(size()) || !(blend>=0 && blend<1)) return {};
        Snapshot out=frames[tick-1];
        if (tick==static_cast<std::int64_t>(size())) return out;
        for (auto& p:out.actors) if (const Pose* to=frames[tick].get(p.id)) {
            p.east+=(to->east-p.east)*blend;
            p.north+=(to->north-p.north)*blend;
            p.yaw=std::fmod(p.yaw+shortTurn(p.yaw,to->yaw)*blend+360.,360.);
            p.speed+=(to->speed-p.speed)*blend;
            p.distance+=(to->distance-p.distance)*blend;
            p.steering+=(to->steering-p.steering)*blend;
        }
        return out;
    }
};
}
