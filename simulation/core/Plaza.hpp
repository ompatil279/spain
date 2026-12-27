#pragma once
#include "Replay.hpp"

namespace UrbanX {
// Disjoint from traffic and controlled crossings. Plaza samples are at 5 Hz.
class Plaza {
    std::vector<Snapshot> rows;
public:
    bool load(std::string_view data) {
        if (data.size()>200000 || data.substr(0,5)!="UXP1 ") return false;
        data.remove_prefix(5);
        unsigned count,crc;
        if (!field(data,count,' ') || count!=300 || !field(data,crc,'\n') || checksum(data)!=crc) return false;
        std::vector<Snapshot> tmp(count);
        std::array<int,12> last{};
        last.fill(-1);
        unsigned prior=0;
        while (!data.empty()) {
            unsigned frame;
            int id,e,n,yaw,action;
            if (!field(data,frame,' ') || frame<prior || frame>=count ||
                !field(data,id,' ') || id<0 || id>=12 ||
                !field(data,e,' ') || e < -2400 || e > -150 ||
                !field(data,n,' ') || n < -1000 || n > 1000 ||
                !field(data,yaw,' ') || yaw<0 || yaw>=36000 ||
                !field(data,action,'\n') || action<0 || action>1) return false;
            Pose p;
            p.id=id; p.east=e; p.north=n; p.yaw=yaw*.01; p.flags=action;
            if (last[id]!=-1) {
                if (last[id]+1!=static_cast<int>(frame)) return false;
                auto* previous=tmp[frame-1].get(id);
                if (!previous) return false;
                double ds=std::hypot(p.east-previous->east,p.north-previous->north);
                if (ds>51) return false;
                p.distance=previous->distance+ds;
            }
            prior=frame;
            last[id]=static_cast<int>(frame);
            tmp[frame].actors.push_back(p);
        }
        if (tmp.front().actors.empty()) return false;
        rows.swap(tmp);
        return true;
    }
    Snapshot sample(std::int64_t tick,double alpha) const {
        if (tick<0 || tick>=static_cast<std::int64_t>(rows.size()*4) || !(alpha>=0 && alpha<1)) return {};
        auto i=static_cast<size_t>(tick/4);
        auto out=rows[i];
        if (i+1==rows.size()) return out;
        double u=(tick%4+alpha)/4.;
        for (auto& a:out.actors) if (auto* b=rows[i+1].get(a.id)) {
            a.east+=(b->east-a.east)*u;
            a.north+=(b->north-a.north)*u;
            a.yaw+=shortTurn(a.yaw,b->yaw)*u;
            a.distance+=(b->distance-a.distance)*u;
        }
        return out;
    }
};
}
