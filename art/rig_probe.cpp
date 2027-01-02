#include "../simulation/core/WalkerRig.hpp"
#include <iostream>
#include <iomanip>
int main() {
    using namespace UrbanX;
    std::cout<<std::setprecision(12)<<"variant,pose,scale,width,bone,parent,x,y,z,u,v,w\n";
    for (int id=0;id<3;++id) for (int pose=0;pose<2;++pose) {
        const auto gait=PlazaGait::sample(10+id*22,id,1);
        auto rig=WalkerRig::solve(id,gait,0,0,pose==0);
        for (auto& b:rig.bones)
            std::cout<<id<<','<<pose<<','<<rig.scale(id)<<','<<rig.breadth(id)<<','<<b.name<<','<<b.parent
                     <<','<<b.head.x<<','<<b.head.y<<','<<b.head.z<<','<<b.tail.x<<','<<b.tail.y<<','<<b.tail.z<<'\n';
    }
}
