#include "../simulation/core/WalkerRig.hpp"
#include <iostream>
#include <iomanip>
int main() {
    using namespace UrbanX;
    std::cout<<std::setprecision(12)<<"variant,pose,scale,width,bone,parent,x,y,z,u,v,w,yaw\n";
    for (int id=0;id<3;++id) for (int pose=0;pose<4;++pose) {
        const auto gait=PlazaGait::sample(10+id*22,id,pose==1 ? 1. : 0.);
        const auto motion=pose==0 ? WalkerMotion{} : WalkerMotion::sample(id,pose==3 ? 108 : 28,0,pose==1 ? 1. : 0.);
        auto rig=WalkerRig::solve(id,gait,0,0,pose==0,motion);
        for (auto& b:rig.bones)
            std::cout<<id<<','<<pose<<','<<rig.scale(id)<<','<<rig.breadth(id)<<','<<b.name<<','<<b.parent
                     <<','<<b.head.x<<','<<b.head.y<<','<<b.head.z<<','<<b.tail.x<<','<<b.tail.y<<','<<b.tail.z<<','<<motion.yaw<<'\n';
    }
}
