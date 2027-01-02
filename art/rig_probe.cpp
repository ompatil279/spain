#include "../simulation/core/WalkerRig.hpp"
#include <iostream>
#include <iomanip>
#include <string_view>

// Synthetic visitor moving across the three subjects, then stepping away.
// Only this offline fixture scripts a visitor. Runtime input is the pawn.
static UrbanX::WalkerAttention reaction(int id,int tick) {
    UrbanX::WalkerAttention result;
    for (int t=1;t<=tick;++t) {
        UrbanX::WalkerFocus focus;
        if (t>=10 && t<97) {
            const double east=3.*(t-54)-61.*(id-1);
            const double north=80.+std::abs(t-54)*3.5;
            focus.consider(east,north,0,true);
        }
        result=result.advance(focus);
    }
    return result;
}

int main(int argc,char** argv) {
    const std::string_view mode=argc==2 ? argv[1] : "";
    const bool preview=mode=="--idle" || mode=="--reaction";
    if (argc!=1 && !preview) return 1;
    using namespace UrbanX;
    std::cout<<std::setprecision(12)<<"variant,pose,scale,width,bone,parent,x,y,z,u,v,w,yaw\n";
    for (int id=0;id<3;++id) for (int pose=0;pose<(preview ? 120 : 5);++pose) {
        const bool bind=!preview && pose==0;
        const double weight=(!preview && pose==1) ? 1. : 0.;
        const int tick=preview ? pose : (pose==4 ? 18+19*id : pose==3 ? 108 : 28);
        const auto gait=PlazaGait::sample(10+id*22,id,weight);
        WalkerAttention attention;
        if (mode=="--reaction" || (!preview && pose==2)) attention=reaction(id,tick);
        if (!preview && pose==4) attention={.4,1,0,1};
        const auto motion=bind ? WalkerMotion{} : WalkerMotion::sample(id,tick,0,weight,attention);
        auto rig=WalkerRig::solve(id,gait,0,0,bind,motion);
        for (auto& b:rig.bones)
            std::cout<<id<<','<<pose<<','<<rig.scale(id)<<','<<rig.breadth(id)<<','<<b.name<<','<<b.parent
                     <<','<<b.head.x<<','<<b.head.y<<','<<b.head.z<<','<<b.tail.x<<','<<b.tail.y<<','<<b.tail.z<<','<<motion.yaw<<'\n';
    }
}
