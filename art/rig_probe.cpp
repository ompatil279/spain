#include "../simulation/core/WalkerRig.hpp"
#include <iostream>
#include <iomanip>
#include <string_view>

int main(int argc,char** argv) {
    const bool preview=argc==2 && std::string_view(argv[1])=="--idle";
    if (argc!=1 && !preview) return 1;
    using namespace UrbanX;
    std::cout<<std::setprecision(12)<<"variant,pose,scale,width,bone,parent,x,y,z,u,v,w,yaw\n";
    for (int id=0;id<3;++id) for (int pose=0;pose<(preview ? 120 : 4);++pose) {
        const bool bind=!preview && pose==0;
        const double weight=(!preview && pose==1) ? 1. : 0.;
        const int tick=preview ? pose : (pose==3 ? 108 : 28);
        const auto gait=PlazaGait::sample(10+id*22,id,weight);
        const auto motion=bind ? WalkerMotion{} : WalkerMotion::sample(id,tick,0,weight);
        auto rig=WalkerRig::solve(id,gait,0,0,bind,motion);
        for (auto& b:rig.bones)
            std::cout<<id<<','<<pose<<','<<rig.scale(id)<<','<<rig.breadth(id)<<','<<b.name<<','<<b.parent
                     <<','<<b.head.x<<','<<b.head.y<<','<<b.head.z<<','<<b.tail.x<<','<<b.tail.y<<','<<b.tail.z<<','<<motion.yaw<<'\n';
    }
}
